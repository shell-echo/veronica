/**
 * Pure-TypeScript, domain-neutral 4-tier catalog display resolver.
 *
 * Resolution hierarchy (highest priority first):
 *  1. Downstream `i18nOverrides` (`catalog.<kind>.<id>.name` / `.description`, or normalized key)
 *  2. Author-provided `LocalizedText` metadata (multi-locale map OR plain string)
 *  3. Built-in platform catalog dictionary (sandbox profiles, governed modules, backend skill packages, core extensions)
 *  4. Raw identifier fallback (`secondaryId` omitted whenever `label` matches `id` case-insensitively)
 *
 * Strictly zero React, zero application config, and zero vertical domain imports or terms.
 */

export type CatalogEntryKind =
  | 'sandbox_profile'
  | 'governed_module'
  | 'skill_package'
  | 'extension';

export type CatalogLocalizedText =
  | string
  | ({ default?: string; en?: string; 'zh-CN'?: string } & Partial<Record<string, string>>);

export type CatalogLabelOverrides = Readonly<Partial<Record<string, string>>>;

export interface CatalogEntryDisplay {
  label: string;
  secondaryId?: string;
  description?: string;
}

export interface BuiltinCatalogLabelEntry {
  readonly name: Readonly<{ en: string; 'zh-CN': string }>;
  readonly description: Readonly<{ en: string; 'zh-CN': string }>;
}

const SANDBOX_CANONICAL_URN_RE = /^veronica\.sandbox\.([a-z][a-z0-9_-]*)@[^/]+\/.+$/i;

function readOwnNonEmptyString(
  obj: Readonly<Partial<Record<string, string>>> | null | undefined,
  key: string,
): string | undefined {
  if (!obj || typeof obj !== 'object') return undefined;
  if (!Object.prototype.hasOwnProperty.call(obj, key)) return undefined;
  const val = obj[key];
  if (typeof val !== 'string') return undefined;
  const trimmed = val.trim();
  return trimmed.length > 0 ? trimmed : undefined;
}

function normalizeLocaleTag(locale: string | undefined): string {
  if (typeof locale !== 'string') return 'en';
  const cleaned = locale.trim().replaceAll('_', '-');
  return cleaned.length > 0 ? cleaned : 'en';
}

/**
 * Resolve a `LocalizedText` value deterministically:
 * exact locale -> case-insensitive exact -> primary language subtag (e.g. `zh-CN` -> `zh`, or matching `zh-*`)
 * -> `'default'` -> `'en'` -> `'en-*'` -> first non-empty own string -> `''`.
 */
export function resolveCatalogLocalizedText(
  text: CatalogLocalizedText | undefined,
  locale: string = 'en',
): string {
  if (!text) return '';
  if (typeof text === 'string') return text;
  if (typeof text !== 'object' || Array.isArray(text)) return '';

  const target = normalizeLocaleTag(locale);
  const targetLower = target.toLowerCase();
  const primary = targetLower.split('-')[0] || '';

  // 1. Exact key
  const exact = readOwnNonEmptyString(text, target);
  if (exact !== undefined) return exact;

  const ownKeys = Object.keys(text);

  // 2. Case-insensitive exact key
  for (const key of ownKeys) {
    if (key.toLowerCase() === targetLower) {
      const hit = readOwnNonEmptyString(text, key);
      if (hit !== undefined) return hit;
    }
  }

  // 3. Exact primary language subtag (e.g. `zh-CN` -> `zh`)
  if (primary) {
    for (const key of ownKeys) {
      if (key.toLowerCase() === primary) {
        const hit = readOwnNonEmptyString(text, key);
        if (hit !== undefined) return hit;
      }
    }
    // 4. Same-language regional sibling (e.g. `zh-TW` -> `zh-CN`, deterministically sorted)
    const siblingKeys = ownKeys
      .filter((k) => {
        const kl = k.toLowerCase();
        return kl.startsWith(`${primary}-`);
      })
      .sort((a, b) => a.localeCompare(b));
    for (const key of siblingKeys) {
      const hit = readOwnNonEmptyString(text, key);
      if (hit !== undefined) return hit;
    }
  }

  // 5. Explicit `default` fallback
  const defVal = readOwnNonEmptyString(text, 'default');
  if (defVal !== undefined) return defVal;

  // 6. English fallback (`en` then `en-*`)
  const enVal = readOwnNonEmptyString(text, 'en');
  if (enVal !== undefined) return enVal;
  for (const key of ownKeys) {
    const kl = key.toLowerCase();
    if (kl === 'en' || kl.startsWith('en-')) {
      const hit = readOwnNonEmptyString(text, key);
      if (hit !== undefined) return hit;
    }
  }

  // 7. First non-empty own string
  for (const key of ownKeys) {
    const hit = readOwnNonEmptyString(text, key);
    if (hit !== undefined) return hit;
  }

  return '';
}

/**
 * Normalize a sandbox profile alias or canonical URN (e.g. `veronica.sandbox.browser@1.0.0/browser-semantic-v1`)
 * into its short profile key (`browser`).
 */
export function normalizeSandboxProfileKey(rawId: string): string {
  const trimmed = (rawId || '').trim();
  if (!trimmed) return '';
  const match = SANDBOX_CANONICAL_URN_RE.exec(trimmed);
  if (match && match[1]) {
    return match[1].toLowerCase();
  }
  return trimmed.toLowerCase();
}

function normalizeGovernedModuleKey(rawId: string): string {
  return (rawId || '').trim().toLowerCase().replaceAll('-', '_');
}

export const BUILTIN_SANDBOX_PROFILE_LABELS: Readonly<Record<string, BuiltinCatalogLabelEntry>> = Object.freeze({
  browser: {
    name: { en: 'Semantic Browser', 'zh-CN': '语义浏览器' },
    description: {
      en: 'Navigate web pages and interact with structured DOM snapshots safely.',
      'zh-CN': '安全访问网页并通过结构化 DOM 语义执行页面交互与信息采集。',
    },
  },
  code_interpreter: {
    name: { en: 'Code Interpreter', 'zh-CN': 'Python 代码解释器' },
    description: {
      en: 'Run isolated Python scripts for data analysis, calculation, and transformation.',
      'zh-CN': '在隔离环境中执行 Python 脚本，用于数据分析、计算与格式处理。',
    },
  },
  document_render: {
    name: { en: 'Document Rendering', 'zh-CN': '文档与幻灯片渲染' },
    description: {
      en: 'Render presentations and office documents into verified visual preview assets.',
      'zh-CN': '将演示文稿与办公文档渲染为可校验的视觉预览产物。',
    },
  },
  exec: {
    name: { en: 'Shell Execution', 'zh-CN': '命令执行' },
    description: {
      en: 'Execute bounded shell commands inside the isolated sandbox.',
      'zh-CN': '在隔离沙箱内执行受限命令行工具与构建脚本。',
    },
  },
  files: {
    name: { en: 'File Operations', 'zh-CN': '文件读写' },
    description: {
      en: 'List, read, edit, and write files inside logical workspace roots.',
      'zh-CN': '在受控逻辑工作区目录内浏览、读取、修改与写入文件。',
    },
  },
  observation: {
    name: { en: 'Live Observation', 'zh-CN': '实时画面观测' },
    description: {
      en: 'Stream read-only live screen frames from an active browser or desktop sandbox.',
      'zh-CN': '只读观测活跃浏览器或桌面沙箱的实时画面状态。',
    },
  },
  recording: {
    name: { en: 'Session Recording', 'zh-CN': '操作录屏归档' },
    description: {
      en: 'Capture bounded replay recordings of sandbox execution sessions for audit.',
      'zh-CN': '录制并归档沙箱执行过程，支持审计与操作回放。',
    },
  },
  takeover: {
    name: { en: 'Human Takeover', 'zh-CN': '人工接管操作' },
    description: {
      en: 'Temporarily hand interactive browser or desktop control to an authorized human operator.',
      'zh-CN': '授权人工操作员临时接管浏览器或桌面沙箱进行交互操作。',
    },
  },
  web_preview: {
    name: { en: 'Web Preview', 'zh-CN': 'Web 实时预览' },
    description: {
      en: 'Experimental isolated preview tunnel for local web servers built in the sandbox.',
      'zh-CN': '实验性隔离预览通道，用于查看沙箱内运行的本地 Web 服务。',
    },
  },
  workspace: {
    name: { en: 'Workspace Filesystem', 'zh-CN': '隔离工作区' },
    description: {
      en: 'Base isolated workspace volume for session files, uploads, and outputs.',
      'zh-CN': '会话专属的隔离文件工作区，用于读写上传文件与产出物。',
    },
  },
});

export const BUILTIN_GOVERNED_MODULE_LABELS: Readonly<Record<string, BuiltinCatalogLabelEntry>> = Object.freeze({
  audit_summary_module: {
    name: { en: 'Audit Summary Module', 'zh-CN': '审计摘要模块' },
    description: {
      en: 'Summarize structured audit entries into a deterministic verifiable digest.',
      'zh-CN': '对结构化审计条目进行汇总并生成可校验的确定性摘要。',
    },
  },
  echo_governed_module: {
    name: { en: 'Echo Reference Module', 'zh-CN': '受治理回显参考模块' },
    description: {
      en: 'Minimal reference module for validating governed admission, isolation, and invocation.',
      'zh-CN': '用于验证受治理模块准入、隔离执行与调用链路的最小参考模块。',
    },
  },
  json_policy_eval_module: {
    name: { en: 'JSON Policy Evaluator', 'zh-CN': 'JSON 策略评估模块' },
    description: {
      en: 'Evaluate structured JSON payloads against deterministic governance rules.',
      'zh-CN': '按确定性治理规则校验结构化 JSON 负载并输出合规结论。',
    },
  },
  workspace_search_module: {
    name: { en: 'Workspace Read-Only Search', 'zh-CN': '工作区只读检索模块' },
    description: {
      en: 'Search approved workspace directories safely with read-only path containment.',
      'zh-CN': '在受控只读路径边界内安全检索工作区文件内容。',
    },
  },
});

export const BUILTIN_SKILL_PACKAGE_LABELS: Readonly<Record<string, BuiltinCatalogLabelEntry>> = Object.freeze({
  'data-analysis-viz': {
    name: { en: 'Data Analysis & Visualization', 'zh-CN': '数据分析与可视化' },
    description: {
      en: 'Reconcile tabular values, units, charts, and written analytical interpretations.',
      'zh-CN': '对表格数据、单位口径、图表与分析报告进行一致性校验与产出。',
    },
  },
  'deep-research': {
    name: { en: 'Deep Research & Citations', 'zh-CN': '深度研究与来源溯源' },
    description: {
      en: 'Produce a decision-ready research report paired with a traceable source register.',
      'zh-CN': '产出决策导向的研究报告，并附带一一对应、可溯源的来源清单。',
    },
  },
  'document-export': {
    name: { en: 'Document & PDF Export', 'zh-CN': '文档与 PDF 导出' },
    description: {
      en: 'Produce publication-ready word-processing documents and verified PDF deliverables.',
      'zh-CN': '生成排版规范、章节完整的 Word 文档与可校验 PDF 交付物。',
    },
  },
  'frontend-design': {
    name: { en: 'Frontend Page Design', 'zh-CN': '前端页面设计' },
    description: {
      en: 'Create an accessible, responsive HTML page with a closed local asset set.',
      'zh-CN': '创建无障碍、响应式的静态前端页面与封闭本地资源包。',
    },
  },
  'ppt-generation': {
    name: { en: 'Presentation Deck Generation', 'zh-CN': '演示文稿生成' },
    description: {
      en: 'Prepare a native presentation deck with verified slide previews and narrative arc.',
      'zh-CN': '生成结构完整的原生演示文稿，并校验每页标题与预览渲染效果。',
    },
  },
});

export const BUILTIN_EXTENSION_LABELS: Readonly<Record<string, BuiltinCatalogLabelEntry>> = Object.freeze({
  'builtin.governance': {
    name: { en: 'Built-in Governance Renderers', 'zh-CN': '内置治理与审计视图' },
    description: {
      en: 'Structured cards and compliance review skill for Veronica governed module tool outputs.',
      'zh-CN': '为 Veronica 受治理模块工具输出提供结构化结果卡片与合规审查技能。',
    },
  },
  'plugin.starter-templates': {
    name: { en: 'Starter Workspace Templates', 'zh-CN': '内置工作区技能模板' },
    description: {
      en: 'Domain-neutral reference plugin with workspace skills and structured artifact previews.',
      'zh-CN': '领域中立的参考插件，内置工作区通用技能模板与结构化产物预览器。',
    },
  },
});

export const BUILTIN_CATALOG_NOTE_LABELS: Readonly<Record<string, Readonly<{ en: string; 'zh-CN': string }>>> =
  Object.freeze({
    local_projection_async_probe: {
      en: 'Showing read-only local governance projection; live upstream health probes run asynchronously outside catalog queries.',
      'zh-CN': '仅展示本地治理投影；实时探活在目录查询之外异步执行。',
    },
  });

function lookupBuiltinEntry(
  kind: CatalogEntryKind,
  rawId: string,
): { key: string; entry: BuiltinCatalogLabelEntry | undefined } {
  const trimmed = (rawId || '').trim();
  if (!trimmed) return { key: '', entry: undefined };
  switch (kind) {
    case 'sandbox_profile': {
      const key = normalizeSandboxProfileKey(trimmed);
      const entry = Object.prototype.hasOwnProperty.call(BUILTIN_SANDBOX_PROFILE_LABELS, key)
        ? BUILTIN_SANDBOX_PROFILE_LABELS[key]
        : undefined;
      return { key, entry };
    }
    case 'governed_module': {
      const key = normalizeGovernedModuleKey(trimmed);
      const entry = Object.prototype.hasOwnProperty.call(BUILTIN_GOVERNED_MODULE_LABELS, key)
        ? BUILTIN_GOVERNED_MODULE_LABELS[key]
        : undefined;
      return { key, entry };
    }
    case 'skill_package': {
      const key = trimmed.toLowerCase();
      const entry = Object.prototype.hasOwnProperty.call(BUILTIN_SKILL_PACKAGE_LABELS, key)
        ? BUILTIN_SKILL_PACKAGE_LABELS[key]
        : undefined;
      return { key, entry };
    }
    case 'extension': {
      const key = trimmed.toLowerCase();
      const entry = Object.prototype.hasOwnProperty.call(BUILTIN_EXTENSION_LABELS, key)
        ? BUILTIN_EXTENSION_LABELS[key]
        : undefined;
      return { key, entry };
    }
  }
}

export interface ResolveCatalogEntryDisplayInput {
  kind: CatalogEntryKind;
  id: string;
  displayName?: CatalogLocalizedText;
  description?: CatalogLocalizedText;
  /** Optional low-priority raw fallback description (used only when Tiers 1-3 supply no description). */
  fallbackDescription?: string;
  locale?: string;
  overrides?: CatalogLabelOverrides;
}

/**
 * Resolve human-readable display metadata for a capability catalog entry using the 4-tier hierarchy:
 *  Tier 1: Downstream `overrides` (`catalog.<kind>.<id>.name` / `.description`, or normalized key)
 *  Tier 2: Author-provided `LocalizedText` (`displayName` / `description`)
 *  Tier 3: Built-in platform dictionary (`BUILTIN_*_LABELS`)
 *  Tier 4: Graceful fallback to raw `id` (with `secondaryId` omitted whenever `label` equals `id`)
 */
export function resolveCatalogEntryDisplay(input: ResolveCatalogEntryDisplayInput): CatalogEntryDisplay {
  const rawId = (input.id || '').trim();
  if (!rawId) {
    return { label: '' };
  }
  const locale = normalizeLocaleTag(input.locale);
  const { key: canonicalKey, entry: builtin } = lookupBuiltinEntry(input.kind, rawId);

  const readOverride = (field: 'name' | 'description'): string | undefined => {
    if (!input.overrides) return undefined;
    const direct = readOwnNonEmptyString(input.overrides, `catalog.${input.kind}.${rawId}.${field}`);
    if (direct !== undefined) return direct;
    if (canonicalKey && canonicalKey !== rawId) {
      const normalized = readOwnNonEmptyString(
        input.overrides,
        `catalog.${input.kind}.${canonicalKey}.${field}`,
      );
      if (normalized !== undefined) return normalized;
    }
    return undefined;
  };

  // Tier 1 -> Tier 2 -> Tier 3 -> Tier 4 for label
  let label = readOverride('name');
  if (!label && input.displayName !== undefined) {
    if (typeof input.displayName === 'string') {
      const trimmedName = input.displayName.trim();
      const lowerName = trimmedName.toLowerCase();
      if (
        trimmedName.length > 0 &&
        lowerName !== rawId.toLowerCase() &&
        lowerName !== canonicalKey.toLowerCase()
      ) {
        label = trimmedName;
      }
    } else {
      const resolved = resolveCatalogLocalizedText(input.displayName, locale);
      if (resolved) label = resolved;
    }
  }
  if (!label && builtin) {
    const resolved = resolveCatalogLocalizedText(builtin.name, locale);
    if (resolved) label = resolved;
  }
  if (!label) {
    label = rawId;
  }

  // Tier 1 -> Tier 2 -> Tier 3 -> Tier 4 for description
  let description = readOverride('description');
  if (!description && input.description !== undefined) {
    const resolved = resolveCatalogLocalizedText(input.description, locale);
    if (resolved) description = resolved;
  }
  if (!description && builtin) {
    const resolved = resolveCatalogLocalizedText(builtin.description, locale);
    if (resolved) description = resolved;
  }
  if (!description && typeof input.fallbackDescription === 'string') {
    const fallback = input.fallbackDescription.trim();
    if (fallback) description = fallback;
  }

  const secondaryId = label.trim().toLowerCase() === rawId.trim().toLowerCase() ? undefined : rawId;

  return {
    label,
    ...(secondaryId !== undefined ? { secondaryId } : {}),
    ...(description !== undefined ? { description } : {}),
  };
}

export type SandboxProfileDisplayInput =
  | string
  | {
      alias?: string;
      canonical_ref?: string;
      display_name?: CatalogLocalizedText;
      display_name_i18n?: CatalogLocalizedText;
      description?: string;
      description_i18n?: CatalogLocalizedText;
    };

export function resolveSandboxProfileDisplay(
  profile: SandboxProfileDisplayInput,
  locale: string = 'en',
  overrides?: CatalogLabelOverrides,
): CatalogEntryDisplay {
  if (typeof profile === 'string') {
    return resolveCatalogEntryDisplay({
      kind: 'sandbox_profile',
      id: profile,
      locale,
      overrides,
    });
  }
  const id = (profile.alias || profile.canonical_ref || '').trim();
  return resolveCatalogEntryDisplay({
    kind: 'sandbox_profile',
    id,
    displayName: profile.display_name_i18n ?? profile.display_name,
    description: profile.description_i18n,
    fallbackDescription: profile.description,
    locale,
    overrides,
  });
}

export type GovernedModuleDisplayInput =
  | string
  | {
      id: string;
      name?: string;
      display_name?: CatalogLocalizedText;
      display_name_i18n?: CatalogLocalizedText;
      description?: string;
      description_i18n?: CatalogLocalizedText;
    };

export function resolveGovernedModuleDisplay(
  mod: GovernedModuleDisplayInput,
  locale: string = 'en',
  overrides?: CatalogLabelOverrides,
): CatalogEntryDisplay {
  if (typeof mod === 'string') {
    return resolveCatalogEntryDisplay({
      kind: 'governed_module',
      id: mod,
      locale,
      overrides,
    });
  }
  return resolveCatalogEntryDisplay({
    kind: 'governed_module',
    id: mod.id,
    displayName: mod.display_name_i18n ?? mod.display_name ?? mod.name,
    description: mod.description_i18n,
    fallbackDescription: mod.description,
    locale,
    overrides,
  });
}

export type SkillPackageDisplayInput =
  | string
  | {
      name: string;
      display_name?: CatalogLocalizedText;
      display_name_i18n?: CatalogLocalizedText;
      description?: string;
      description_i18n?: CatalogLocalizedText;
    };

export function resolveSkillPackageDisplay(
  pkg: SkillPackageDisplayInput,
  locale: string = 'en',
  overrides?: CatalogLabelOverrides,
): CatalogEntryDisplay {
  if (typeof pkg === 'string') {
    return resolveCatalogEntryDisplay({
      kind: 'skill_package',
      id: pkg,
      locale,
      overrides,
    });
  }
  return resolveCatalogEntryDisplay({
    kind: 'skill_package',
    id: pkg.name,
    displayName: pkg.display_name_i18n ?? pkg.display_name,
    description: pkg.description_i18n,
    fallbackDescription: pkg.description,
    locale,
    overrides,
  });
}

export type ExtensionDisplayInput =
  | string
  | {
      id: string;
      name?: CatalogLocalizedText;
      display_name?: CatalogLocalizedText;
      display_name_i18n?: CatalogLocalizedText;
      description?: CatalogLocalizedText;
      description_i18n?: CatalogLocalizedText;
    };

export function resolveExtensionDisplay(
  ext: ExtensionDisplayInput,
  locale: string = 'en',
  overrides?: CatalogLabelOverrides,
): CatalogEntryDisplay {
  if (typeof ext === 'string') {
    return resolveCatalogEntryDisplay({
      kind: 'extension',
      id: ext,
      locale,
      overrides,
    });
  }
  return resolveCatalogEntryDisplay({
    kind: 'extension',
    id: ext.id,
    displayName: ext.display_name_i18n ?? ext.display_name ?? ext.name,
    description: ext.description_i18n ?? ext.description,
    locale,
    overrides,
  });
}

/**
 * Resolve a structured catalog `note_code` (e.g. `local_projection_async_probe`) into localized copy,
 * supporting Tier-1 downstream overrides (`catalog.note.<noteCode>`) and falling back gracefully to
 * raw `fallbackNote` for unknown or custom backend notes.
 */
export function resolveCatalogNoteText(
  noteCode: string | null | undefined,
  fallbackNote: string | null | undefined,
  locale: string = 'en',
  overrides?: CatalogLabelOverrides,
): string {
  const code = typeof noteCode === 'string' ? noteCode.trim() : '';
  if (code) {
    const override = readOwnNonEmptyString(overrides, `catalog.note.${code}`);
    if (override !== undefined) return override;
    if (Object.prototype.hasOwnProperty.call(BUILTIN_CATALOG_NOTE_LABELS, code)) {
      const resolved = resolveCatalogLocalizedText(BUILTIN_CATALOG_NOTE_LABELS[code], locale);
      if (resolved) return resolved;
    }
  }
  return typeof fallbackNote === 'string' ? fallbackNote.trim() : '';
}
