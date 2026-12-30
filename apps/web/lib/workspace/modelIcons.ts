export const AUTO_ROUTE_MODEL_ID = '__auto__';
export const MAX_MODEL_ICON_LENGTH = 512;

export const ALLOWED_ICON_RASTER_EXTENSIONS = [
  '.png',
  '.jpg',
  '.jpeg',
  '.webp',
  '.gif',
  '.avif',
  '.ico',
] as const;

export type ModelIconPresetGroup = 'brand' | 'capability';

export interface ModelIconPresetDef {
  key: BuiltinModelIconKey;
  labelEn: string;
  labelZh: string;
  group: ModelIconPresetGroup;
}

export const BUILTIN_MODEL_ICON_KEYS = [
  'deepseek',
  'deepseek-reasoner',
  'openai',
  'anthropic',
  'claude',
  'gemini',
  'qwen',
  'glm',
  'moonshot',
  'kimi',
  'llama',
  'mistral',
  'cohere',
  'xai',
  'grok',
  'minimax',
  'doubao',
  'ollama',
  'vllm',
  'vision',
  'image',
  'arbiter',
  'reasoning',
  'audio',
  'video',
  'code',
  'auto',
  'sparkle',
  'cpu',
  'globe',
  'bot',
  'zap',
  'openrouter',
  'azure',
  'bedrock',
  'vertex',
  'siliconflow',
  'volcengine',
  'aliyun',
  'huggingface',
  'perplexity',
  'nvidia',
  'hunyuan',
  'stepfun',
  'yi',
  'baichuan',
] as const;

export type BuiltinModelIconKey = (typeof BUILTIN_MODEL_ICON_KEYS)[number];

const BUILTIN_ICON_KEY_SET: ReadonlySet<string> = new Set(BUILTIN_MODEL_ICON_KEYS);

export const BUILTIN_MODEL_ICON_PRESETS: readonly ModelIconPresetDef[] = [
  // Brands & Model Families
  { key: 'deepseek', labelEn: 'DeepSeek', labelZh: 'DeepSeek', group: 'brand' },
  { key: 'deepseek-reasoner', labelEn: 'DeepSeek R1', labelZh: 'DeepSeek 推理', group: 'brand' },
  { key: 'openai', labelEn: 'OpenAI / GPT', labelZh: 'OpenAI / GPT', group: 'brand' },
  { key: 'anthropic', labelEn: 'Anthropic', labelZh: 'Anthropic', group: 'brand' },
  { key: 'claude', labelEn: 'Claude', labelZh: 'Claude', group: 'brand' },
  { key: 'gemini', labelEn: 'Gemini', labelZh: 'Gemini', group: 'brand' },
  { key: 'qwen', labelEn: 'Qwen', labelZh: '通义千问', group: 'brand' },
  { key: 'glm', labelEn: 'GLM / Zhipu', labelZh: '智谱 GLM', group: 'brand' },
  { key: 'moonshot', labelEn: 'Moonshot', labelZh: '月之暗面', group: 'brand' },
  { key: 'kimi', labelEn: 'Kimi', labelZh: 'Kimi', group: 'brand' },
  { key: 'llama', labelEn: 'Llama / Meta', labelZh: 'Llama', group: 'brand' },
  { key: 'mistral', labelEn: 'Mistral', labelZh: 'Mistral', group: 'brand' },
  { key: 'cohere', labelEn: 'Cohere', labelZh: 'Cohere', group: 'brand' },
  { key: 'xai', labelEn: 'xAI', labelZh: 'xAI', group: 'brand' },
  { key: 'grok', labelEn: 'Grok', labelZh: 'Grok', group: 'brand' },
  { key: 'minimax', labelEn: 'MiniMax', labelZh: 'MiniMax', group: 'brand' },
  { key: 'doubao', labelEn: 'Doubao', labelZh: '豆包', group: 'brand' },
  { key: 'ollama', labelEn: 'Ollama', labelZh: 'Ollama', group: 'brand' },
  { key: 'vllm', labelEn: 'vLLM', labelZh: 'vLLM', group: 'brand' },
  // Capabilities & General
  { key: 'vision', labelEn: 'Vision', labelZh: '视觉理解', group: 'capability' },
  { key: 'image', labelEn: 'Image Gen', labelZh: '图像生成', group: 'capability' },
  { key: 'arbiter', labelEn: 'Arbiter', labelZh: '安全仲裁', group: 'capability' },
  { key: 'reasoning', labelEn: 'Reasoning', labelZh: '深度推理', group: 'capability' },
  { key: 'audio', labelEn: 'Audio / Realtime', labelZh: '语音实时', group: 'capability' },
  { key: 'video', labelEn: 'Video', labelZh: '视频生成', group: 'capability' },
  { key: 'code', labelEn: 'Coding', labelZh: '代码引擎', group: 'capability' },
  { key: 'auto', labelEn: 'Auto Route', labelZh: '自动路由', group: 'capability' },
  { key: 'sparkle', labelEn: 'Sparkle', labelZh: '通用智能', group: 'capability' },
  { key: 'cpu', labelEn: 'Compute', labelZh: '本地算力', group: 'capability' },
  { key: 'globe', labelEn: 'Cloud API', labelZh: '云端接口', group: 'capability' },
  { key: 'bot', labelEn: 'Assistant', labelZh: '智能助手', group: 'capability' },
  { key: 'zap', labelEn: 'Fast / Turbo', labelZh: '极速模型', group: 'capability' },
  // Cloud Gateways & Additional Official Model Families
  { key: 'openrouter', labelEn: 'OpenRouter', labelZh: 'OpenRouter', group: 'brand' },
  { key: 'azure', labelEn: 'Azure AI', labelZh: 'Azure AI', group: 'brand' },
  { key: 'bedrock', labelEn: 'AWS Bedrock', labelZh: 'AWS Bedrock', group: 'brand' },
  { key: 'vertex', labelEn: 'Vertex AI', labelZh: 'Vertex AI', group: 'brand' },
  { key: 'siliconflow', labelEn: 'SiliconFlow', labelZh: '硅基流动', group: 'brand' },
  { key: 'volcengine', labelEn: 'Volcengine', labelZh: '火山引擎', group: 'brand' },
  { key: 'aliyun', labelEn: 'Aliyun', labelZh: '阿里云百炼', group: 'brand' },
  { key: 'huggingface', labelEn: 'Hugging Face', labelZh: 'Hugging Face', group: 'brand' },
  { key: 'perplexity', labelEn: 'Perplexity', labelZh: 'Perplexity', group: 'brand' },
  { key: 'nvidia', labelEn: 'NVIDIA', labelZh: 'NVIDIA', group: 'brand' },
  { key: 'hunyuan', labelEn: 'Hunyuan', labelZh: '腾讯混元', group: 'brand' },
  { key: 'stepfun', labelEn: 'StepFun', labelZh: '阶跃星辰', group: 'brand' },
  { key: 'yi', labelEn: 'Yi / 01.AI', labelZh: '零一万物 Yi', group: 'brand' },
  { key: 'baichuan', labelEn: 'Baichuan', labelZh: '百川智能', group: 'brand' },
] as const;

export function isBuiltinModelIconKey(value: string | null | undefined): value is BuiltinModelIconKey {
  if (!value) return false;
  return BUILTIN_ICON_KEY_SET.has(value.trim().toLowerCase());
}

export interface ModelIconValidationResult {
  valid: boolean;
  normalized: string | null;
  kind: 'empty' | 'preset' | 'url' | 'invalid';
  reason?:
    | 'too-long'
    | 'unsafe-chars'
    | 'unknown-key'
    | 'unsafe-scheme'
    | 'unsafe-url'
    | 'forbidden-ip'
    | 'must-be-raster-image';
}

function hasAllowedRasterExtension(pathname: string): boolean {
  const lower = pathname.toLowerCase();
  return ALLOWED_ICON_RASTER_EXTENSIONS.some((ext) => lower.endsWith(ext));
}

function isForbiddenIpv4Octets(a: number, b: number): boolean {
  // Unspecified 0.0.0.0/8, link-local 169.254.0.0/16, multicast 224.0.0.0/4
  if (a === 0) return true;
  if (a === 169 && b === 254) return true;
  if (a >= 224 && a <= 239) return true;
  return false;
}

function isForbiddenIpHost(hostname: string): boolean {
  const host = hostname.replace(/^\[|\]$/g, '').toLowerCase().replace(/\.+$/, '');
  if (!host) return true;
  // IPv4 dotted quad check
  const ipv4Match = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(host);
  if (ipv4Match) {
    const octets = ipv4Match.slice(1).map((n) => Number.parseInt(n, 10));
    if (octets.some((o) => Number.isNaN(o) || o < 0 || o > 255)) return true;
    return isForbiddenIpv4Octets(octets[0], octets[1]);
  }
  // IPv6 check (unspecified ::, link-local fe80::/10, multicast ff00::/8, IPv4-mapped ::ffff:...)
  if (host.includes(':')) {
    if (host === '::' || /^0*(?::0*)+$/.test(host)) return true;
    if (/^fe[89ab][0-9a-f]:/i.test(host)) return true;
    if (/^ff[0-9a-f]{2}:/i.test(host)) return true;
    const mappedHex = /^(?:(?:0{1,4}:){5}|::)ffff:([0-9a-f]{1,4}):([0-9a-f]{1,4})$/i.exec(host);
    if (mappedHex) {
      const hi = Number.parseInt(mappedHex[1], 16);
      const a = (hi >> 8) & 0xff;
      const b = hi & 0xff;
      return isForbiddenIpv4Octets(a, b);
    }
    const mappedV4 = /^(?:(?:0{1,4}:){5}|::)ffff:(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/i.exec(host);
    if (mappedV4) {
      const octets = mappedV4.slice(1).map((n) => Number.parseInt(n, 10));
      if (octets.some((o) => Number.isNaN(o) || o < 0 || o > 255)) return true;
      return isForbiddenIpv4Octets(octets[0], octets[1]);
    }
  }
  return false;
}

const INVALID_PERCENT_ESCAPE_RE = /%(?![0-9a-f]{2})/i;

function hasUnsafePathSegments(pathname: string): boolean {
  if (!pathname || INVALID_PERCENT_ESCAPE_RE.test(pathname)) return true;
  const segments = pathname.split('/');
  for (const seg of segments) {
    if (seg === '..' || seg === '.') return true;
    let decoded: string;
    try {
      decoded = decodeURIComponent(seg);
    } catch {
      return true;
    }
    if (decoded === '..' || decoded === '.' || decoded.includes('/') || decoded.includes('\\')) {
      return true;
    }
    for (let i = 0; i < decoded.length; i += 1) {
      const code = decoded.charCodeAt(i);
      if (code <= 0x20 || code === 0x7f) return true;
    }
  }
  return false;
}

/**
 * Strict fail-closed icon validator mirroring backend `validate_model_icon`.
 * Accepts:
 * - empty / null (auto / inherit)
 * - curated built-in icon keys
 * - same-origin relative raster image paths (`/icons/model.png`)
 * - HTTPS raster image URLs (`https://cdn.example.com/model.webp`)
 */
export function validateModelIconValue(raw: string | null | undefined): ModelIconValidationResult {
  if (raw == null) {
    return { valid: true, normalized: null, kind: 'empty' };
  }
  const cleaned = raw.trim();
  if (!cleaned) {
    return { valid: true, normalized: null, kind: 'empty' };
  }
  if (cleaned.length > MAX_MODEL_ICON_LENGTH) {
    return { valid: false, normalized: null, kind: 'invalid', reason: 'too-long' };
  }
  for (let i = 0; i < cleaned.length; i += 1) {
    const code = cleaned.charCodeAt(i);
    if (code <= 0x20 || code === 0x7f) {
      return { valid: false, normalized: null, kind: 'invalid', reason: 'unsafe-chars' };
    }
  }
  if (cleaned.includes('\\') || cleaned.includes('#')) {
    return { valid: false, normalized: null, kind: 'invalid', reason: 'unsafe-chars' };
  }

  const lower = cleaned.toLowerCase();
  if (BUILTIN_ICON_KEY_SET.has(lower)) {
    return { valid: true, normalized: lower, kind: 'preset' };
  }

  // Same-origin relative path
  if (cleaned.startsWith('/')) {
    if (cleaned.startsWith('//')) {
      return { valid: false, normalized: null, kind: 'invalid', reason: 'unsafe-url' };
    }
    const qIdx = cleaned.indexOf('?');
    const rawPath = qIdx === -1 ? cleaned : cleaned.slice(0, qIdx);
    if (hasUnsafePathSegments(rawPath)) {
      return { valid: false, normalized: null, kind: 'invalid', reason: 'unsafe-url' };
    }
    if (!hasAllowedRasterExtension(rawPath)) {
      return { valid: false, normalized: null, kind: 'invalid', reason: 'must-be-raster-image' };
    }
    return { valid: true, normalized: cleaned, kind: 'url' };
  }

  if (!cleaned.includes(':')) {
    return { valid: false, normalized: null, kind: 'invalid', reason: 'unknown-key' };
  }

  const schemeEnd = cleaned.indexOf(':');
  const rawScheme = cleaned.slice(0, schemeEnd).toLowerCase();
  if (rawScheme !== 'https') {
    return { valid: false, normalized: null, kind: 'invalid', reason: 'unsafe-scheme' };
  }
  if (!lower.startsWith('https://')) {
    return { valid: false, normalized: null, kind: 'invalid', reason: 'unsafe-url' };
  }

  let parsed: URL;
  try {
    parsed = new URL(cleaned);
  } catch {
    return { valid: false, normalized: null, kind: 'invalid', reason: 'unsafe-url' };
  }

  if (parsed.protocol !== 'https:') {
    return { valid: false, normalized: null, kind: 'invalid', reason: 'unsafe-scheme' };
  }
  const afterScheme = cleaned.slice('https://'.length);
  const slashIdx = afterScheme.indexOf('/');
  const qIdxAfterScheme = afterScheme.indexOf('?');
  const authEnd =
    slashIdx === -1
      ? qIdxAfterScheme === -1
        ? afterScheme.length
        : qIdxAfterScheme
      : qIdxAfterScheme === -1
        ? slashIdx
        : Math.min(slashIdx, qIdxAfterScheme);
  const rawAuthority = afterScheme.slice(0, authEnd);
  if (
    !parsed.hostname ||
    rawAuthority.includes('@') ||
    parsed.username ||
    parsed.password ||
    parsed.hash
  ) {
    return { valid: false, normalized: null, kind: 'invalid', reason: 'unsafe-url' };
  }
  if (isForbiddenIpHost(parsed.hostname)) {
    return { valid: false, normalized: null, kind: 'invalid', reason: 'forbidden-ip' };
  }
  // Check raw path before URL normalization collapses `..`
  const rawPathAndQuery = slashIdx === -1 ? '' : afterScheme.slice(slashIdx);
  const rawPath = rawPathAndQuery.split('?')[0] ?? '';
  if (!rawPath || hasUnsafePathSegments(rawPath) || hasUnsafePathSegments(parsed.pathname)) {
    return { valid: false, normalized: null, kind: 'invalid', reason: 'unsafe-url' };
  }
  if (!hasAllowedRasterExtension(parsed.pathname)) {
    return { valid: false, normalized: null, kind: 'invalid', reason: 'must-be-raster-image' };
  }

  return { valid: true, normalized: cleaned, kind: 'url' };
}

export function inferModelIconPreset(modelId: string, modelRole?: string | null): BuiltinModelIconKey {
  const id = (modelId || '').trim().toLowerCase();
  if (!id || id === AUTO_ROUTE_MODEL_ID || id === 'auto') return 'auto';

  // Explicit cloud / gateway provider prefixes
  if (id.includes('openrouter')) return 'openrouter';
  if (id.includes('azure')) return 'azure';
  if (
    id.includes('bedrock') ||
    id.includes('amazon.nova') ||
    id.includes('amazon.titan') ||
    /(?:^|[/._-])titan(?:[-._/]|$)/.test(id)
  ) {
    return 'bedrock';
  }
  if (id.includes('vertex')) return 'vertex';
  if (id.includes('siliconflow')) return 'siliconflow';
  if (
    id.includes('volcengine') ||
    id === 'ark' ||
    id.startsWith('ark-') ||
    id.startsWith('ark/') ||
    id.startsWith('ep-')
  ) {
    return 'volcengine';
  }
  if (id.includes('aliyun') || id.includes('dashscope') || id.includes('bailian')) return 'aliyun';
  if (id.includes('huggingface') || id.startsWith('hf:') || id.startsWith('hf/')) return 'huggingface';
  if (id === 'ollama' || id.startsWith('ollama/') || id.startsWith('ollama:')) return 'ollama';
  if (id === 'vllm' || id.startsWith('vllm/') || id.startsWith('vllm:')) return 'vllm';

  if (id.includes('deepseek')) {
    return id.includes('reasoner') || id.includes('-r1') ? 'deepseek-reasoner' : 'deepseek';
  }
  if (id.includes('vision') || id.includes('-vl') || id.startsWith('vl-')) return 'vision';
  if (
    id.includes('imagen') ||
    id.includes('dall-e') ||
    id.includes('flux') ||
    id.includes('image-gen') ||
    id.includes('midjourney')
  ) {
    return 'image';
  }
  if (id.includes('arbiter') || id.includes('judge') || id.startsWith('jev-')) return 'arbiter';
  if (
    id.startsWith('gpt-') ||
    id.startsWith('chatgpt-') ||
    /^o[134](-|$)/.test(id) ||
    id.includes('openai')
  ) {
    return 'openai';
  }
  if (id.includes('claude')) return 'claude';
  if (id.includes('anthropic')) return 'anthropic';
  if (id.includes('gemini')) return 'gemini';
  if (id.includes('qwen') || id.includes('qwq')) return 'qwen';
  if (id.includes('glm') || id.includes('zhipu')) return 'glm';
  if (id.includes('kimi')) return 'kimi';
  if (id.includes('moonshot')) return 'moonshot';
  if (id.includes('nvidia') || id.includes('nemotron')) return 'nvidia';
  if (id.includes('llama')) return 'llama';
  if (id.includes('mistral') || id.includes('mixtral') || id.includes('codestral')) return 'mistral';
  if (id.includes('cohere') || id.includes('command-r')) return 'cohere';
  if (id.includes('grok')) return 'grok';
  if (id.includes('xai')) return 'xai';
  if (id.includes('minimax') || id.includes('abab')) return 'minimax';
  if (id.includes('doubao')) return 'doubao';
  if (id.includes('perplexity') || id === 'sonar' || id.startsWith('sonar-') || id.includes('/sonar')) {
    return 'perplexity';
  }
  if (id.includes('hunyuan')) return 'hunyuan';
  if (id.includes('stepfun') || id === 'step' || id.startsWith('step-') || id.includes('/step-')) {
    return 'stepfun';
  }
  if (
    id === 'yi' ||
    id.startsWith('yi-') ||
    id.includes('/yi-') ||
    id.includes('01-ai') ||
    id.includes('01ai')
  ) {
    return 'yi';
  }
  if (id.includes('baichuan')) return 'baichuan';
  if (id.includes('ollama')) return 'ollama';
  if (id.includes('vllm')) return 'vllm';
  if (id.includes('coder') || id.includes('codex')) return 'code';
  if (id.includes('reasoner') || id.includes('thinking')) return 'reasoning';

  const role = (modelRole || '').trim().toLowerCase();
  if (role === 'vision_understand') return 'vision';
  if (role === 'image_generation') return 'image';
  if (role === 'judge_arbiter') return 'arbiter';
  if (role === 'video_generation') return 'video';
  if (role === 'realtime_interactive') return 'audio';
  return 'cpu';
}

export const inferModelIconFromId = inferModelIconPreset;

export type ResolvedModelIcon =
  | {
      kind: 'preset';
      preset: BuiltinModelIconKey;
      source: 'offering' | 'provider' | 'fallback';
    }
  | {
      kind: 'url';
      url: string;
      fallbackPreset: BuiltinModelIconKey;
      source: 'offering' | 'provider';
    };

/**
 * Resolve the effective icon to render for a model with strict precedence:
 *   1. Offering-configured icon (`offeringIcon` / `icon`)
 *   2. Provider-configured icon (`providerIcon`)
 *   3. Smart fallback inferred from `modelId` (and optional `modelRole`)
 */
export function resolveEffectiveModelIcon(params: {
  modelId: string;
  offeringIcon?: string | null;
  providerIcon?: string | null;
  modelRole?: string | null;
}): ResolvedModelIcon {
  const smartFallback = inferModelIconPreset(params.modelId, params.modelRole);
  const provVal = validateModelIconValue(params.providerIcon);
  const offVal = validateModelIconValue(params.offeringIcon);

  if (offVal.valid && offVal.kind === 'preset' && offVal.normalized) {
    return {
      kind: 'preset',
      preset: offVal.normalized as BuiltinModelIconKey,
      source: 'offering',
    };
  }
  if (offVal.valid && offVal.kind === 'url' && offVal.normalized) {
    const fallbackPreset =
      provVal.valid && provVal.kind === 'preset' && provVal.normalized
        ? (provVal.normalized as BuiltinModelIconKey)
        : smartFallback;
    return {
      kind: 'url',
      url: offVal.normalized,
      fallbackPreset,
      source: 'offering',
    };
  }
  if (provVal.valid && provVal.kind === 'preset' && provVal.normalized) {
    return {
      kind: 'preset',
      preset: provVal.normalized as BuiltinModelIconKey,
      source: 'provider',
    };
  }
  if (provVal.valid && provVal.kind === 'url' && provVal.normalized) {
    return {
      kind: 'url',
      url: provVal.normalized,
      fallbackPreset: smartFallback,
      source: 'provider',
    };
  }
  return {
    kind: 'preset',
    preset: smartFallback,
    source: 'fallback',
  };
}

export interface RoutingCatalogOffering {
  offering_id: string;
  provider_id?: string;
  model_id: string;
  display_name?: string;
  model_role?: string;
  tier?: string;
  priority?: number;
  tenant_scope?: string | null;
  icon?: string | null;
  offering_icon?: string | null;
  provider_icon?: string | null;
  capabilities?: {
    max_output_tokens?: number;
    capture_reasoning?: boolean;
    supports_tools?: boolean;
    supports_image_input?: boolean;
    temperature_policy?: string;
  };
}

export interface RoutingCatalogProvider {
  provider_id: string;
  display_name?: string;
  icon?: string | null;
  models?: string[];
  tenant_scope?: string | null;
}

export interface ResolvedCatalogModelMeta {
  modelId: string;
  displayName: string | null;
  modelRole: string | null;
  tier: string | null;
  providerId: string | null;
  offeringIcon: string | null;
  providerIcon: string | null;
}

function matchProviderPatternScore(patterns: readonly string[] | undefined, modelId: string): number {
  if (!patterns || patterns.length === 0) return 0;
  let best = 0;
  for (const pat of patterns) {
    if (pat === modelId) return 3;
    if (pat.endsWith('*')) {
      const prefix = pat.slice(0, -1);
      if (modelId.startsWith(prefix)) {
        best = Math.max(best, prefix ? 2 : 1);
      }
    }
  }
  return best;
}

export function resolveCatalogModelMeta(
  modelId: string,
  offerings: readonly RoutingCatalogOffering[],
  providers: readonly RoutingCatalogProvider[] = [],
): ResolvedCatalogModelMeta | null {
  const cleanId = (modelId || '').trim();
  if (!cleanId || cleanId === AUTO_ROUTE_MODEL_ID) return null;

  const provById = new Map<string, RoutingCatalogProvider>();
  for (const p of providers) {
    provById.set(p.provider_id, p);
  }

  const matchedOfferings = offerings.filter((o) => o.model_id === cleanId);
  if (matchedOfferings.length > 0) {
    matchedOfferings.sort((a, b) => {
      const aScope = a.tenant_scope ? 0 : 1;
      const bScope = b.tenant_scope ? 0 : 1;
      if (aScope !== bScope) return aScope - bScope;
      const aPrio = typeof a.priority === 'number' ? a.priority : 100;
      const bPrio = typeof b.priority === 'number' ? b.priority : 100;
      if (aPrio !== bPrio) return aPrio - bPrio;
      return a.offering_id.localeCompare(b.offering_id);
    });
    const best = matchedOfferings[0];
    const prov = best.provider_id ? provById.get(best.provider_id) : undefined;
    // Preserve offering > provider precedence: use explicit offering_icon when provided,
    // otherwise fall back to catalog's resolved icon (which already honors offering > provider).
    const offeringIcon =
      best.offering_icon !== undefined ? best.offering_icon : (best.icon ?? null);
    const providerIcon = best.provider_icon ?? prov?.icon ?? null;
    return {
      modelId: cleanId,
      displayName: best.display_name?.trim() || null,
      modelRole: best.model_role?.trim() || null,
      tier: best.tier?.trim() || null,
      providerId: best.provider_id?.trim() || null,
      offeringIcon: offeringIcon || null,
      providerIcon: providerIcon || null,
    };
  }

  // Fallback for legacy pattern-only models registered on a provider without a model_offering row
  let bestProv: RoutingCatalogProvider | null = null;
  let bestScopeRank = -1;
  let bestScore = 0;
  for (const p of providers) {
    const score = matchProviderPatternScore(p.models, cleanId);
    if (score <= 0) continue;
    const scopeRank = p.tenant_scope ? 1 : 0;
    if (
      !bestProv ||
      scopeRank > bestScopeRank ||
      (scopeRank === bestScopeRank && score > bestScore) ||
      (scopeRank === bestScopeRank && score === bestScore && p.provider_id < bestProv.provider_id)
    ) {
      bestProv = p;
      bestScopeRank = scopeRank;
      bestScore = score;
    }
  }
  if (bestProv) {
    return {
      modelId: cleanId,
      displayName: null,
      modelRole: null,
      tier: null,
      providerId: bestProv.provider_id,
      offeringIcon: null,
      providerIcon: bestProv.icon ?? null,
    };
  }
  return null;
}

export function resolveModelRoleBadge(
  modelId: string,
  locale: string,
  modelRole?: string | null,
): string | null {
  const zh = locale === 'zh-CN';
  const role = (modelRole || '').trim().toLowerCase();
  switch (role) {
    case 'vision_understand':
      return zh ? '视觉' : 'Vision';
    case 'image_generation':
      return zh ? '生图' : 'Image';
    case 'judge_arbiter':
      return zh ? '仲裁' : 'Arbiter';
    case 'video_generation':
      return zh ? '视频' : 'Video';
    case 'realtime_interactive':
      return zh ? '实时' : 'Realtime';
    default:
      break;
  }

  const preset = inferModelIconPreset(modelId, modelRole);
  switch (preset) {
    case 'deepseek-reasoner':
    case 'reasoning':
      return zh ? '推理' : 'Reason';
    case 'vision':
      return zh ? '视觉' : 'Vision';
    case 'image':
      return zh ? '生图' : 'Image';
    case 'arbiter':
      return zh ? '仲裁' : 'Arbiter';
    case 'video':
      return zh ? '视频' : 'Video';
    case 'audio':
      return zh ? '语音' : 'Audio';
    default:
      return null;
  }
}

export function getPresetIconLabel(preset: BuiltinModelIconKey, locale: string): string {
  const found = BUILTIN_MODEL_ICON_PRESETS.find((p) => p.key === preset);
  if (!found) return preset;
  return locale === 'zh-CN' ? found.labelZh : found.labelEn;
}
