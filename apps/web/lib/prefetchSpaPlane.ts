/**
 * CSP-safe, zero-dependency hover/focus asset pre-warmer for cross-SPA plane transitions
 * (`/chat` <-> `/tenant` <-> `/admin`).
 *
 * Security invariants:
 * - Strictly accepts same-origin relative paths (`href.startsWith('/') && !href.startsWith('//')`).
 * - Bounded linear-time HTML scanning (no ReDoS, no inline scripts, no DOM HTML parsing/eval).
 * - Strictly validates extracted script/stylesheet URLs against same-origin Vite hashed asset paths
 *   (`/assets/*`, `/tenant/assets/*`, `/admin/assets/*`) with zero traversal or external origins.
 * - Deduplicates both fetched plane paths and injected `<link>` hints in `document.head`.
 */

import {
  cacheSpaPlaneManifest,
  extractSpaPlaneManifest,
  resolveSpaPlaneIdForPathname,
} from './spaPlaneHost.ts';

const MAX_HTML_SCAN_CHARS = 64 * 1024;
const MAX_PRELOAD_SCRIPTS = 16;
const MAX_PRELOAD_STYLES = 8;

const CONTROL_OR_SPACE_RE = /[\u0000-\u001f\u007f\s\\]/;

// Bounded linear-time tag extractors (no nested quantifiers).
const SCRIPT_TAG_RE = /<script\b[^>]{1,512}>/gi;
const LINK_TAG_RE = /<link\b[^>]{1,512}>/gi;
const TYPE_MODULE_RE = /\btype\s*=\s*(?:"module"|'module')/i;
const SRC_ATTR_RE = /\bsrc\s*=\s*(?:"([^"<>]{1,256})"|'([^'<>]{1,256})')/i;
const REL_ATTR_RE = /\brel\s*=\s*(?:"([^"<>]{1,64})"|'([^'<>]{1,64})')/i;
const HREF_ATTR_RE = /\bhref\s*=\s*(?:"([^"<>]{1,256})"|'([^'<>]{1,256})')/i;

// Strict same-origin Vite hashed asset allowlist for the 3 authenticated SPAs.
const ALLOWED_SCRIPT_ASSET_RE = /^\/(?:(?:tenant|admin)\/)?assets\/[A-Za-z0-9._-]+\.(?:m?js)$/;
const ALLOWED_STYLE_ASSET_RE = /^\/(?:(?:tenant|admin)\/)?assets\/[A-Za-z0-9._-]+\.css$/;

const prefetchedPlanes = new Set<string>();
const injectedLinkKeys = new Set<string>();

export interface ExtractedSpaPreloadAssets {
  scripts: string[];
  styles: string[];
}

export function normalizeSameOriginSpaHref(href: string): string | null {
  if (typeof href !== 'string') return null;
  const trimmed = href.trim();
  if (!trimmed || CONTROL_OR_SPACE_RE.test(trimmed)) return null;
  if (!trimmed.startsWith('/') || trimmed.startsWith('//')) return null;

  const withoutHash = trimmed.split('#', 1)[0] ?? '';
  const pathname = withoutHash.split('?', 1)[0] ?? '';
  if (!pathname.startsWith('/') || pathname.startsWith('//') || pathname.includes('..')) {
    return null;
  }
  const collapsed = pathname.replace(/\/+$/, '');
  return collapsed || '/';
}

function isAllowedSpaAssetUrl(rawUrl: string, kind: 'script' | 'style'): boolean {
  if (typeof rawUrl !== 'string') return false;
  const trimmed = rawUrl.trim();
  if (!trimmed || trimmed.includes('..') || CONTROL_OR_SPACE_RE.test(trimmed)) return false;
  if (!trimmed.startsWith('/') || trimmed.startsWith('//')) return false;
  return kind === 'script'
    ? ALLOWED_SCRIPT_ASSET_RE.test(trimmed)
    : ALLOWED_STYLE_ASSET_RE.test(trimmed);
}

/**
 * Extract strictly validated same-origin Vite module scripts and stylesheets from a fetched SPA HTML document.
 */
export function extractSpaPreloadAssets(html: string): ExtractedSpaPreloadAssets {
  if (typeof html !== 'string' || !html) {
    return { scripts: [], styles: [] };
  }
  const bounded = html.length > MAX_HTML_SCAN_CHARS ? html.slice(0, MAX_HTML_SCAN_CHARS) : html;
  const scriptSet = new Set<string>();
  const styleSet = new Set<string>();

  SCRIPT_TAG_RE.lastIndex = 0;
  let match: RegExpExecArray | null;
  while ((match = SCRIPT_TAG_RE.exec(bounded)) !== null) {
    if (scriptSet.size >= MAX_PRELOAD_SCRIPTS) break;
    const tag = match[0];
    if (!TYPE_MODULE_RE.test(tag)) continue;
    const srcMatch = SRC_ATTR_RE.exec(tag);
    const src = srcMatch?.[1] ?? srcMatch?.[2] ?? '';
    if (isAllowedSpaAssetUrl(src, 'script')) {
      scriptSet.add(src.trim());
    }
  }

  LINK_TAG_RE.lastIndex = 0;
  while ((match = LINK_TAG_RE.exec(bounded)) !== null) {
    const tag = match[0];
    const relMatch = REL_ATTR_RE.exec(tag);
    const rel = (relMatch?.[1] ?? relMatch?.[2] ?? '').trim().toLowerCase();
    if (rel !== 'stylesheet' && rel !== 'modulepreload') continue;
    const hrefMatch = HREF_ATTR_RE.exec(tag);
    const href = hrefMatch?.[1] ?? hrefMatch?.[2] ?? '';
    if (rel === 'stylesheet') {
      if (styleSet.size < MAX_PRELOAD_STYLES && isAllowedSpaAssetUrl(href, 'style')) {
        styleSet.add(href.trim());
      }
    } else if (rel === 'modulepreload') {
      if (scriptSet.size < MAX_PRELOAD_SCRIPTS && isAllowedSpaAssetUrl(href, 'script')) {
        scriptSet.add(href.trim());
      }
    }
  }

  return {
    scripts: Array.from(scriptSet),
    styles: Array.from(styleSet),
  };
}

function hasExistingHeadLink(head: HTMLHeadElement, rel: string, href: string): boolean {
  try {
    const links =
      typeof head.getElementsByTagName === 'function'
        ? head.getElementsByTagName('link')
        : typeof head.querySelectorAll === 'function'
          ? head.querySelectorAll('link')
          : [];
    for (let i = 0; i < links.length; i += 1) {
      const el = links[i];
      const elRel = (el.getAttribute('rel') ?? '').trim().toLowerCase();
      const elHref = (el.getAttribute('href') ?? '').trim();
      if (elRel === rel && elHref === href) {
        return true;
      }
    }
  } catch {
    // ignore DOM query quirks
  }
  return false;
}

function appendPreloadLink(
  doc: Document,
  params: { rel: 'modulepreload' | 'prefetch'; href: string; as?: 'style' },
): void {
  const head = doc.head;
  if (!head || typeof doc.createElement !== 'function') return;
  const key = `${params.rel}:${params.as ?? ''}:${params.href}`;
  if (injectedLinkKeys.has(key)) return;
  if (hasExistingHeadLink(head, params.rel, params.href)) {
    injectedLinkKeys.add(key);
    return;
  }
  try {
    const link = doc.createElement('link');
    link.setAttribute('rel', params.rel);
    if (params.as) {
      link.setAttribute('as', params.as);
    }
    link.setAttribute('href', params.href);
    // Matches Vite's `crossorigin` attribute on module scripts and stylesheets so the browser
    // reuses the exact same preloaded/prefetched cache entry without double-fetching.
    link.setAttribute('crossorigin', '');
    head.appendChild(link);
    injectedLinkKeys.add(key);
  } catch {
    // ignore DOM append errors cleanly
  }
}

function isSaveDataEnabled(): boolean {
  try {
    const nav = globalThis.navigator as
      | (Navigator & { connection?: { saveData?: boolean } })
      | undefined;
    return nav?.connection?.saveData === true;
  } catch {
    return false;
  }
}

export function resetSpaPlanePrefetchCacheForTests(): void {
  prefetchedPlanes.clear();
  injectedLinkKeys.clear();
}

/**
 * Speculatively pre-warm a same-origin target SPA plane's JS modules and CSS stylesheets on hover/focus.
 * Safe to invoke repeatedly: deduplicated per normalized path and completely fail-silent on errors.
 */
export async function prefetchSpaPlane(
  href: string,
  options?: { fetchImpl?: typeof fetch; doc?: Document },
): Promise<void> {
  const normalizedPath = normalizeSameOriginSpaHref(href);
  if (!normalizedPath) return;
  if (prefetchedPlanes.has(normalizedPath)) return;

  const doc = options?.doc ?? (typeof document !== 'undefined' ? document : undefined);
  if (!doc || !doc.head) return;
  if (!options?.fetchImpl && isSaveDataEnabled()) return;

  const fetchFn = options?.fetchImpl ?? globalThis.fetch;
  if (typeof fetchFn !== 'function') return;

  prefetchedPlanes.add(normalizedPath);

  try {
    const res = await fetchFn(normalizedPath, {
      method: 'GET',
      credentials: 'same-origin',
      headers: { Accept: 'text/html' },
      priority: 'low',
    } as RequestInit);
    if (!res.ok) return;
    const contentType = res.headers?.get?.('content-type') ?? '';
    if (contentType && !contentType.toLowerCase().includes('text/html')) return;

    const html = await res.text();
    const { scripts, styles } = extractSpaPreloadAssets(html);
    const targetPlaneId = resolveSpaPlaneIdForPathname(normalizedPath);
    if (targetPlaneId) {
      const manifest = extractSpaPlaneManifest(html, targetPlaneId);
      if (manifest) {
        cacheSpaPlaneManifest(manifest);
      }
    }

    for (const scriptHref of scripts) {
      appendPreloadLink(doc, { rel: 'modulepreload', href: scriptHref });
    }
    for (const styleHref of styles) {
      appendPreloadLink(doc, { rel: 'prefetch', as: 'style', href: styleHref });
    }
  } catch {
    // Ignore speculative prefetch network/abort errors silently.
  }
}
