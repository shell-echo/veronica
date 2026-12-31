/**
 * Pure TypeScript (zero-React, zero-Next) App UI Capability Manifest contract (`v1`).
 *
 * Decouples the Control Plane from downstream application React bundles (`studio.config.ts`)
 * by expressing an application's declared UI skills and UI extensions as bounded,
 * schema-validated pure JSON served via `GET /api/config/ui-capabilities`.
 */

export type UiManifestLocale = 'en' | 'zh-CN';

export type UiManifestLocalizedText =
  | string
  | ({ default?: string; en?: string; 'zh-CN'?: string } & Partial<Record<string, string>>);

export interface UiCapabilitySkillEntry {
  id: string;
  name: UiManifestLocalizedText;
  category?: string;
  description?: UiManifestLocalizedText;
  slash_command?: string;
  plugin_id?: string;
}

export interface UiCapabilityExtensionEntry {
  id: string;
  name: UiManifestLocalizedText;
  slug?: string;
  description?: UiManifestLocalizedText;
}

export interface UiCapabilityManifestV1 {
  version: 1;
  app_id: string;
  generated_at?: string;
  ui_skills: UiCapabilitySkillEntry[];
  ui_extensions: UiCapabilityExtensionEntry[];
}

export type UiCapabilityManifestValidationResult =
  | { ok: true; manifest: UiCapabilityManifestV1 }
  | { ok: false; error: string };

export interface FetchUiCapabilityManifestResult {
  ok: boolean;
  manifest: UiCapabilityManifestV1;
  error?: string;
}

export const UI_CAPABILITY_MANIFEST_VERSION = 1 as const;
export const UI_CAPABILITY_MANIFEST_MAX_BYTES = 256 * 1024;
export const UI_CAPABILITY_MANIFEST_MAX_ITEMS = 256;

export const UI_CAPABILITY_ID_RE = /^[a-z0-9][a-z0-9._-]{0,63}$/;
export const UI_CAPABILITY_APP_ID_RE = /^[a-z0-9][a-z0-9._-]{0,63}$/;
export const UI_CAPABILITY_CATEGORY_RE = /^[a-z0-9][a-z0-9._-]{0,63}$/;
export const UI_CAPABILITY_SLASH_CMD_RE = /^\/[a-z0-9][a-z0-9_-]{0,31}$/;
export const UI_CAPABILITY_SLUG_RE = /^[a-z0-9][a-z0-9_-]{0,47}$/;
export const UI_MANIFEST_LOCALE_KEY_RE = /^(?:[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*|default)$/;
export const UI_MANIFEST_MAX_LOCALES_PER_FIELD = 16;

const CONTROL_CHAR_RE = /[\u0000-\u001f\u007f]/;
const MAX_NAME_LEN = 160;
const MAX_DESC_LEN = 512;
const MAX_TIMESTAMP_LEN = 64;

const ALLOWED_MANIFEST_KEYS = new Set([
  'version',
  'app_id',
  'generated_at',
  'ui_skills',
  'ui_extensions',
]);

const ALLOWED_SKILL_KEYS = new Set([
  'id',
  'name',
  'category',
  'description',
  'slash_command',
  'plugin_id',
]);

const ALLOWED_EXTENSION_KEYS = new Set([
  'id',
  'name',
  'slug',
  'description',
]);

const FORBIDDEN_PROTO_KEYS = new Set(['__proto__', 'constructor', 'prototype']);

function isPlainObject(value: unknown): value is Record<string, unknown> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) {
    return false;
  }
  const proto = Object.getPrototypeOf(value);
  return proto === Object.prototype || proto === null;
}

function validateSafeText(
  value: unknown,
  field: string,
  maxLen: number,
  allowEmpty = false,
): { ok: true; text: string } | { ok: false; error: string } {
  if (typeof value !== 'string') {
    return { ok: false, error: `invalid-${field}-type` };
  }
  const trimmed = value.trim();
  if (!allowEmpty && trimmed.length === 0) {
    return { ok: false, error: `empty-${field}` };
  }
  if (trimmed.length > maxLen) {
    return { ok: false, error: `${field}-too-long` };
  }
  if (CONTROL_CHAR_RE.test(trimmed)) {
    return { ok: false, error: `invalid-${field}-control-chars` };
  }
  return { ok: true, text: trimmed };
}

function validateLocalizedText(
  value: unknown,
  field: string,
  maxLen: number,
): { ok: true; text: UiManifestLocalizedText } | { ok: false; error: string } {
  if (typeof value === 'string') {
    return validateSafeText(value, field, maxLen);
  }
  if (!isPlainObject(value)) {
    return { ok: false, error: `invalid-${field}-type` };
  }
  const keys = Object.keys(value);
  if (keys.length === 0) {
    return { ok: false, error: `empty-${field}` };
  }
  if (keys.length > UI_MANIFEST_MAX_LOCALES_PER_FIELD) {
    return { ok: false, error: `${field}-too-many-locales` };
  }
  const staged: Record<string, string> = Object.create(null);
  const seenLower = new Set<string>();
  for (const key of keys) {
    if (!Object.hasOwn(value, key)) continue;
    if (FORBIDDEN_PROTO_KEYS.has(key) || !UI_MANIFEST_LOCALE_KEY_RE.test(key)) {
      return { ok: false, error: `unexpected-${field}-locale:${key}` };
    }
    const lowerKey = key.toLowerCase();
    if (seenLower.has(lowerKey)) {
      return { ok: false, error: `duplicate-${field}-locale:${key}` };
    }
    seenLower.add(lowerKey);
    const valRes = validateSafeText(value[key], `${field}.${key}`, maxLen);
    if (!valRes.ok) return valRes;
    staged[key] = valRes.text;
  }
  const clean: Record<string, string> = {};
  for (const [k, v] of Object.entries(staged)) {
    Object.defineProperty(clean, k, {
      value: v,
      enumerable: true,
      writable: true,
      configurable: true,
    });
  }
  return { ok: true, text: clean };
}

export function isValidCapabilityId(id: string): boolean {
  return typeof id === 'string' && UI_CAPABILITY_ID_RE.test(id.trim());
}

function readOwnLocalizedValue(
  obj: Readonly<Partial<Record<string, string>>>,
  key: string,
): string | undefined {
  if (!Object.hasOwn(obj, key)) return undefined;
  const val = obj[key];
  if (typeof val !== 'string') return undefined;
  const trimmed = val.trim();
  return trimmed.length > 0 ? trimmed : undefined;
}

export function resolveManifestLocalizedText(
  text: UiManifestLocalizedText | undefined,
  locale: UiManifestLocale | string = 'en',
): string {
  if (!text) return '';
  if (typeof text === 'string') return text;
  if (typeof text !== 'object' || Array.isArray(text)) return '';

  const target = (typeof locale === 'string' ? locale.trim().replaceAll('_', '-') : '') || 'en';
  const targetLower = target.toLowerCase();
  const primary = targetLower.split('-')[0] || '';

  const exact = readOwnLocalizedValue(text, target);
  if (exact !== undefined) return exact;

  const ownKeys = Object.keys(text);
  for (const key of ownKeys) {
    if (key.toLowerCase() === targetLower) {
      const hit = readOwnLocalizedValue(text, key);
      if (hit !== undefined) return hit;
    }
  }
  if (primary) {
    for (const key of ownKeys) {
      if (key.toLowerCase() === primary) {
        const hit = readOwnLocalizedValue(text, key);
        if (hit !== undefined) return hit;
      }
    }
    const siblingKeys = ownKeys
      .filter((k) => k.toLowerCase().startsWith(`${primary}-`))
      .sort((a, b) => a.localeCompare(b));
    for (const key of siblingKeys) {
      const hit = readOwnLocalizedValue(text, key);
      if (hit !== undefined) return hit;
    }
  }

  const defVal = readOwnLocalizedValue(text, 'default');
  if (defVal !== undefined) return defVal;

  const enVal = readOwnLocalizedValue(text, 'en');
  if (enVal !== undefined) return enVal;
  for (const key of ownKeys) {
    const kl = key.toLowerCase();
    if (kl === 'en' || kl.startsWith('en-')) {
      const hit = readOwnLocalizedValue(text, key);
      if (hit !== undefined) return hit;
    }
  }

  for (const key of ownKeys) {
    const hit = readOwnLocalizedValue(text, key);
    if (hit !== undefined) return hit;
  }
  return '';
}

export function createEmptyUiCapabilityManifest(appId = 'default'): UiCapabilityManifestV1 {
  const normalizedAppId = UI_CAPABILITY_APP_ID_RE.test(appId.trim()) ? appId.trim() : 'default';
  return {
    version: UI_CAPABILITY_MANIFEST_VERSION,
    app_id: normalizedAppId,
    ui_skills: [],
    ui_extensions: [],
  };
}

/**
 * Strictly validate an untrusted value as `UiCapabilityManifestV1`.
 * Rejects unknown/extra keys (preventing accidental secret leakage), enforces strict ID patterns,
 * rejects duplicate IDs, and bounds collection and string sizes.
 */
export function validateUiCapabilityManifest(raw: unknown): UiCapabilityManifestValidationResult {
  if (!isPlainObject(raw)) {
    return { ok: false, error: 'manifest-must-be-object' };
  }
  for (const key of Object.keys(raw)) {
    if (!ALLOWED_MANIFEST_KEYS.has(key)) {
      return { ok: false, error: `manifest-unexpected-field:${key}` };
    }
  }
  if (raw.version !== UI_CAPABILITY_MANIFEST_VERSION) {
    return { ok: false, error: 'manifest-unsupported-version' };
  }
  if (typeof raw.app_id !== 'string' || !UI_CAPABILITY_APP_ID_RE.test(raw.app_id.trim())) {
    return { ok: false, error: 'manifest-invalid-app-id' };
  }
  const appId = raw.app_id.trim();

  let generatedAt: string | undefined;
  if (raw.generated_at !== undefined) {
    const tsRes = validateSafeText(raw.generated_at, 'generated_at', MAX_TIMESTAMP_LEN);
    if (!tsRes.ok) return tsRes;
    generatedAt = tsRes.text;
  }

  if (!Array.isArray(raw.ui_skills)) {
    return { ok: false, error: 'manifest-ui-skills-must-be-array' };
  }
  if (raw.ui_skills.length > UI_CAPABILITY_MANIFEST_MAX_ITEMS) {
    return { ok: false, error: 'manifest-ui-skills-limit-exceeded' };
  }

  if (!Array.isArray(raw.ui_extensions)) {
    return { ok: false, error: 'manifest-ui-extensions-must-be-array' };
  }
  if (raw.ui_extensions.length > UI_CAPABILITY_MANIFEST_MAX_ITEMS) {
    return { ok: false, error: 'manifest-ui-extensions-limit-exceeded' };
  }

  const seenSkillIds = new Set<string>();
  const uiSkills: UiCapabilitySkillEntry[] = [];
  for (let i = 0; i < raw.ui_skills.length; i += 1) {
    const item = raw.ui_skills[i];
    if (!isPlainObject(item)) {
      return { ok: false, error: `manifest-skill-invalid-object:${i}` };
    }
    for (const key of Object.keys(item)) {
      if (!ALLOWED_SKILL_KEYS.has(key)) {
        return { ok: false, error: `manifest-skill-unexpected-field:${key}` };
      }
    }
    if (typeof item.id !== 'string' || !UI_CAPABILITY_ID_RE.test(item.id.trim())) {
      return { ok: false, error: `manifest-skill-invalid-id:${i}` };
    }
    const id = item.id.trim();
    if (seenSkillIds.has(id)) {
      return { ok: false, error: `manifest-skill-duplicate-id:${id}` };
    }
    seenSkillIds.add(id);

    const nameRes = validateLocalizedText(item.name, 'skill.name', MAX_NAME_LEN);
    if (!nameRes.ok) return nameRes;

    const entry: UiCapabilitySkillEntry = {
      id,
      name: nameRes.text,
    };

    if (item.category !== undefined) {
      if (typeof item.category !== 'string' || !UI_CAPABILITY_CATEGORY_RE.test(item.category.trim())) {
        return { ok: false, error: `manifest-skill-invalid-category:${id}` };
      }
      entry.category = item.category.trim();
    }
    if (item.description !== undefined) {
      const descRes = validateLocalizedText(item.description, 'skill.description', MAX_DESC_LEN);
      if (!descRes.ok) return descRes;
      entry.description = descRes.text;
    }
    if (item.slash_command !== undefined) {
      if (typeof item.slash_command !== 'string' || !UI_CAPABILITY_SLASH_CMD_RE.test(item.slash_command.trim().toLowerCase())) {
        return { ok: false, error: `manifest-skill-invalid-slash-command:${id}` };
      }
      entry.slash_command = item.slash_command.trim().toLowerCase();
    }
    if (item.plugin_id !== undefined) {
      if (typeof item.plugin_id !== 'string' || !UI_CAPABILITY_ID_RE.test(item.plugin_id.trim())) {
        return { ok: false, error: `manifest-skill-invalid-plugin-id:${id}` };
      }
      entry.plugin_id = item.plugin_id.trim();
    }
    uiSkills.push(entry);
  }

  const seenExtIds = new Set<string>();
  const uiExtensions: UiCapabilityExtensionEntry[] = [];
  for (let i = 0; i < raw.ui_extensions.length; i += 1) {
    const item = raw.ui_extensions[i];
    if (!isPlainObject(item)) {
      return { ok: false, error: `manifest-extension-invalid-object:${i}` };
    }
    for (const key of Object.keys(item)) {
      if (!ALLOWED_EXTENSION_KEYS.has(key)) {
        return { ok: false, error: `manifest-extension-unexpected-field:${key}` };
      }
    }
    if (typeof item.id !== 'string' || !UI_CAPABILITY_ID_RE.test(item.id.trim())) {
      return { ok: false, error: `manifest-extension-invalid-id:${i}` };
    }
    const id = item.id.trim();
    if (seenExtIds.has(id)) {
      return { ok: false, error: `manifest-extension-duplicate-id:${id}` };
    }
    seenExtIds.add(id);

    const nameRes = validateLocalizedText(item.name, 'extension.name', MAX_NAME_LEN);
    if (!nameRes.ok) return nameRes;

    const entry: UiCapabilityExtensionEntry = {
      id,
      name: nameRes.text,
    };

    if (item.slug !== undefined) {
      if (typeof item.slug !== 'string' || !UI_CAPABILITY_SLUG_RE.test(item.slug.trim().toLowerCase())) {
        return { ok: false, error: `manifest-extension-invalid-slug:${id}` };
      }
      entry.slug = item.slug.trim().toLowerCase();
    }
    if (item.description !== undefined) {
      const descRes = validateLocalizedText(item.description, 'extension.description', MAX_DESC_LEN);
      if (!descRes.ok) return descRes;
      entry.description = descRes.text;
    }
    uiExtensions.push(entry);
  }

  const manifest: UiCapabilityManifestV1 = {
    version: UI_CAPABILITY_MANIFEST_VERSION,
    app_id: appId,
    ...(generatedAt ? { generated_at: generatedAt } : {}),
    ui_skills: uiSkills,
    ui_extensions: uiExtensions,
  };
  return { ok: true, manifest };
}

/**
 * Parse and validate a bounded UTF-8 JSON manifest payload.
 */
export function parseUiCapabilityManifestJson(
  rawJson: string,
  maxBytes = UI_CAPABILITY_MANIFEST_MAX_BYTES,
): UiCapabilityManifestValidationResult {
  if (typeof rawJson !== 'string') {
    return { ok: false, error: 'manifest-json-must-be-string' };
  }
  const byteLen = new TextEncoder().encode(rawJson).byteLength;
  if (byteLen > maxBytes) {
    return { ok: false, error: 'manifest-payload-too-large' };
  }
  let parsed: unknown;
  try {
    parsed = JSON.parse(rawJson);
  } catch {
    return { ok: false, error: 'manifest-invalid-json' };
  }
  return validateUiCapabilityManifest(parsed);
}

/**
 * Validate and serialize a `UiCapabilityManifestV1` deterministically.
 */
export function serializeUiCapabilityManifest(manifest: UiCapabilityManifestV1, pretty = true): string {
  const checked = validateUiCapabilityManifest(manifest);
  if (!checked.ok) {
    throw new Error(checked.error);
  }
  return JSON.stringify(checked.manifest, null, pretty ? 2 : undefined);
}

export interface ManifestCatalogSkillInput {
  id: string;
  name: UiManifestLocalizedText;
  category?: string;
  description?: UiManifestLocalizedText;
  slashCommand?: string;
  pluginId?: string;
}

export interface ManifestCatalogPluginInput {
  id: string;
  name: UiManifestLocalizedText;
  description?: UiManifestLocalizedText;
}

export interface ManifestCatalogPageInput {
  slug: string;
  title: UiManifestLocalizedText;
  description?: UiManifestLocalizedText;
}

/**
 * Build a validated `UiCapabilityManifestV1` from plain structural catalog inputs
 * (intended for build-time manifest emitters; carries zero React or studio.config imports).
 */
export function buildUiCapabilityManifestFromCatalog(input: {
  appId: string;
  generatedAt?: string;
  skills: readonly ManifestCatalogSkillInput[];
  plugins: readonly ManifestCatalogPluginInput[];
  extensionPages?: readonly ManifestCatalogPageInput[];
}): UiCapabilityManifestV1 {
  const uiSkills: UiCapabilitySkillEntry[] = input.skills.map((sk) => ({
    id: sk.id,
    name: sk.name,
    ...(sk.category ? { category: sk.category } : {}),
    ...(sk.description ? { description: sk.description } : {}),
    ...(sk.slashCommand ? { slash_command: sk.slashCommand } : {}),
    ...(sk.pluginId ? { plugin_id: sk.pluginId } : {}),
  }));

  const uiExtensions: UiCapabilityExtensionEntry[] = input.plugins.map((pl) => ({
    id: pl.id,
    name: pl.name,
    ...(pl.description ? { description: pl.description } : {}),
  }));

  const seenIds = new Set(uiExtensions.map((e) => e.id));
  for (const page of input.extensionPages ?? []) {
    const slug = page.slug.trim().toLowerCase();
    const pageId = `ext.${slug}`;
    if (seenIds.has(pageId)) continue;
    seenIds.add(pageId);
    const hasTitle = resolveManifestLocalizedText(page.title, 'en').length > 0;
    const hasDesc = page.description ? resolveManifestLocalizedText(page.description, 'en').length > 0 : false;
    uiExtensions.push({
      id: pageId,
      name: hasTitle ? page.title : slug,
      slug,
      ...(hasDesc && page.description ? { description: page.description } : {}),
    });
  }

  const candidate: UiCapabilityManifestV1 = {
    version: UI_CAPABILITY_MANIFEST_VERSION,
    app_id: input.appId,
    ...(input.generatedAt ? { generated_at: input.generatedAt } : {}),
    ui_skills: uiSkills,
    ui_extensions: uiExtensions,
  };
  const checked = validateUiCapabilityManifest(candidate);
  if (!checked.ok) {
    throw new Error(checked.error);
  }
  return checked.manifest;
}

/**
 * Fetch and strictly validate the App UI Capability Manifest from the BFF (`GET /api/config/ui-capabilities`).
 * Always returns a safe empty fallback manifest on transport/validation failure so Control Plane remains usable
 * via manual ID-tag input even when no app manifest is mounted.
 */
export async function fetchUiCapabilityManifest(options?: {
  url?: string;
  signal?: AbortSignal;
  fetchImpl?: typeof fetch;
}): Promise<FetchUiCapabilityManifestResult> {
  const fallback = createEmptyUiCapabilityManifest();
  const targetUrl = options?.url ?? '/api/config/ui-capabilities';
  const fetchFn = options?.fetchImpl ?? globalThis.fetch;
  if (typeof fetchFn !== 'function') {
    return { ok: false, manifest: fallback, error: 'fetch-unavailable' };
  }
  if (options?.signal?.aborted) {
    return { ok: false, manifest: fallback, error: 'aborted' };
  }
  let res: Response;
  try {
    res = await fetchFn(targetUrl, {
      method: 'GET',
      headers: { Accept: 'application/json' },
      credentials: 'same-origin',
    });
  } catch (err) {
    return {
      ok: false,
      manifest: fallback,
      error: err instanceof Error ? err.message : 'manifest-fetch-failed',
    };
  }
  if (options?.signal?.aborted) {
    return { ok: false, manifest: fallback, error: 'aborted' };
  }
  if (!res.ok) {
    return {
      ok: false,
      manifest: fallback,
      error: `manifest-http-${res.status}`,
    };
  }
  let rawText: string;
  try {
    rawText = await res.text();
  } catch {
    return { ok: false, manifest: fallback, error: 'manifest-read-failed' };
  }
  if (options?.signal?.aborted) {
    return { ok: false, manifest: fallback, error: 'aborted' };
  }
  const parsed = parseUiCapabilityManifestJson(rawText);
  if (!parsed.ok) {
    return { ok: false, manifest: fallback, error: parsed.error };
  }
  return { ok: true, manifest: parsed.manifest };
}
