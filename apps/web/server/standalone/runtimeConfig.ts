import { lstatSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  UI_CAPABILITY_MANIFEST_MAX_BYTES,
  createEmptyUiCapabilityManifest,
  parseUiCapabilityManifestJson,
  type UiCapabilityManifestV1,
} from '../../lib/capabilities/uiCapabilityManifest.ts';
import { resolveConfiguredIsolatedPreviewOrigin } from '../../lib/security/csp.ts';

export interface StandaloneRuntimeConfig {
  isolatedPreviewOrigin: string;
  allowSandboxedHtmlInteraction: boolean;
  controlPlaneUrl: string;
  platformApiEnabled: boolean;
}

export interface RuntimeConfigOptions {
  env?: Record<string, string | undefined>;
  platformApiEnabled?: boolean;
}

export interface UiCapabilityManifestLoadOptions {
  env?: Record<string, string | undefined>;
  manifestPath?: string;
  manifestJson?: string;
}

export type UiCapabilityManifestLoadResult =
  | { ok: true; manifest: UiCapabilityManifestV1; source: 'inline-env' | 'file' | 'default' }
  | { ok: false; status: 500; error: string };

const CONTROL_CHAR_RE = /[\u0000-\u001f\u007f]/;

/**
 * Parse `BFF_ENABLE_PLATFORM_API` (default `true` for co-hosted deployments; `'0'` / `'false'` disables).
 */
export function isPlatformApiEnabled(env: Record<string, string | undefined> = process.env): boolean {
  const raw = env.BFF_ENABLE_PLATFORM_API?.trim().toLowerCase();
  if (raw === '0' || raw === 'false' || raw === 'off' || raw === 'no') {
    return false;
  }
  return true;
}

function parseBooleanFlag(raw: string | undefined): boolean {
  if (!raw) return false;
  const norm = raw.trim().toLowerCase();
  return norm === '1' || norm === 'true';
}

/**
 * Normalize `controlPlaneUrl` to either a safe app-relative path (default `'/admin'`)
 * or an explicit `http:` / `https:` URL without credentials. Rejects `javascript:`, `//`, etc.
 */
export function normalizeControlPlaneUrl(raw: string | undefined, fallback = '/admin'): string {
  if (typeof raw !== 'string') return fallback;
  const trimmed = raw.trim();
  if (!trimmed || CONTROL_CHAR_RE.test(trimmed) || /\s/.test(trimmed)) {
    return fallback;
  }
  if (trimmed.startsWith('/')) {
    if (trimmed.startsWith('//') || trimmed.includes('\\')) {
      return fallback;
    }
    return trimmed;
  }
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
      return fallback;
    }
    if (parsed.username || parsed.password) {
      return fallback;
    }
    return parsed.toString().replace(/\/+$/, '');
  } catch {
    return fallback;
  }
}

/**
 * Build strictly non-secret runtime client configuration served by `GET /api/config`.
 * Never reads or exposes private keys, session secrets, OIDC client secrets, or internal URLs.
 */
export function buildStandaloneRuntimeConfig(options?: RuntimeConfigOptions): StandaloneRuntimeConfig {
  const env = options?.env ?? process.env;
  const isolatedPreviewOrigin = resolveConfiguredIsolatedPreviewOrigin(env);
  const allowSandboxedHtmlInteraction = parseBooleanFlag(
    env.VERONICA_ALLOW_SANDBOXED_HTML_INTERACTION ?? env.NEXT_PUBLIC_ALLOW_SANDBOXED_HTML_INTERACTION,
  );
  const controlPlaneUrl = normalizeControlPlaneUrl(
    env.CONTROL_PLANE_URL ?? env.VERONICA_CONTROL_PLANE_URL ?? env.NEXT_PUBLIC_CONTROL_PLANE_URL,
    '/admin',
  );
  const platformApiEnabled =
    options?.platformApiEnabled !== undefined ? options.platformApiEnabled : isPlatformApiEnabled(env);

  return {
    isolatedPreviewOrigin,
    allowSandboxedHtmlInteraction,
    controlPlaneUrl,
    platformApiEnabled,
  };
}

export function buildRuntimeConfigResponse(options?: RuntimeConfigOptions): Response {
  const cfg = buildStandaloneRuntimeConfig(options);
  return Response.json(cfg, {
    status: 200,
    headers: {
      'Cache-Control': 'no-store, private',
      'X-Content-Type-Options': 'nosniff',
    },
  });
}

/**
 * Load and validate the pure-JSON App UI Capability Manifest fail-closed.
 *
 * Precedence:
 * 1. Explicit `manifestJson` option or `VERONICA_UI_CAPABILITIES_MANIFEST_JSON` / `BFF_UI_CAPABILITIES_MANIFEST_JSON`
 * 2. Explicit `manifestPath` option or `VERONICA_UI_CAPABILITIES_MANIFEST_PATH` / `BFF_UI_CAPABILITIES_MANIFEST_PATH`
 * 3. Safe empty default manifest (`{ version: 1, app_id: 'default', ui_skills: [], ui_extensions: [] }`)
 *
 * When a manifest source IS explicitly configured, malformed JSON, symlinks, non-regular files,
 * oversized payloads (>256 KiB), invalid IDs, or unexpected keys fail closed without leaking paths or secrets.
 */
export function loadUiCapabilityManifest(options?: UiCapabilityManifestLoadOptions): UiCapabilityManifestLoadResult {
  const env = options?.env ?? process.env;
  const inlineJson =
    options?.manifestJson !== undefined
      ? options.manifestJson
      : env.VERONICA_UI_CAPABILITIES_MANIFEST_JSON ?? env.BFF_UI_CAPABILITIES_MANIFEST_JSON;

  if (inlineJson !== undefined && inlineJson.trim().length > 0) {
    const parsed = parseUiCapabilityManifestJson(inlineJson, UI_CAPABILITY_MANIFEST_MAX_BYTES);
    if (!parsed.ok) {
      return { ok: false, status: 500, error: parsed.error };
    }
    return { ok: true, manifest: parsed.manifest, source: 'inline-env' };
  }

  const configuredPath =
    options?.manifestPath !== undefined
      ? options.manifestPath
      : env.VERONICA_UI_CAPABILITIES_MANIFEST_PATH ?? env.BFF_UI_CAPABILITIES_MANIFEST_PATH;

  if (configuredPath !== undefined && configuredPath.trim().length > 0) {
    const trimmedPath = configuredPath.trim();
    if (CONTROL_CHAR_RE.test(trimmedPath)) {
      return { ok: false, status: 500, error: 'manifest-path-invalid' };
    }
    const resolvedPath = resolve(trimmedPath);
    let stat;
    try {
      stat = lstatSync(resolvedPath);
    } catch {
      return { ok: false, status: 500, error: 'manifest-file-unreadable' };
    }
    if (stat.isSymbolicLink() || !stat.isFile()) {
      return { ok: false, status: 500, error: 'manifest-file-must-be-regular-file' };
    }
    if (stat.size > UI_CAPABILITY_MANIFEST_MAX_BYTES) {
      return { ok: false, status: 500, error: 'manifest-payload-too-large' };
    }
    let rawText: string;
    try {
      rawText = readFileSync(resolvedPath, 'utf8');
    } catch {
      return { ok: false, status: 500, error: 'manifest-file-unreadable' };
    }
    const parsed = parseUiCapabilityManifestJson(rawText, UI_CAPABILITY_MANIFEST_MAX_BYTES);
    if (!parsed.ok) {
      return { ok: false, status: 500, error: parsed.error };
    }
    return { ok: true, manifest: parsed.manifest, source: 'file' };
  }

  return {
    ok: true,
    manifest: createEmptyUiCapabilityManifest('default'),
    source: 'default',
  };
}

export function buildUiCapabilitiesManifestResponse(options?: UiCapabilityManifestLoadOptions): Response {
  const loaded = loadUiCapabilityManifest(options);
  if (!loaded.ok) {
    return Response.json(
      { error: 'ui-capability-manifest-invalid', reason: loaded.error },
      {
        status: loaded.status,
        headers: {
          'Cache-Control': 'no-store, private',
          'X-Content-Type-Options': 'nosniff',
        },
      },
    );
  }
  return Response.json(loaded.manifest, {
    status: 200,
    headers: {
      'Cache-Control': 'no-store, private',
      'X-Content-Type-Options': 'nosniff',
    },
  });
}
