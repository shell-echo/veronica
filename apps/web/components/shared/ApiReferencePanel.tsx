import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  BookOpen,
  Boxes,
  Check,
  ChevronDown,
  ChevronRight,
  Code2,
  Copy,
  Download,
  FileCode2,
  Globe,
  Languages,
  Layers,
  Lock,
  Radio,
  RefreshCw,
  Search,
  Server,
  Shield,
  Terminal,
  X,
} from 'lucide-react';
import { useI18n } from '@/lib/i18n/I18nProvider';
import { apiJson, safeAbort } from '@/lib/studioApi';
import { toast } from '@/lib/toast';
import { cn } from '@/lib/utils';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';

export type ApiReferenceScope = 'tenant' | 'platform';
export type ApiReferenceSubView = 'guide' | 'backend' | 'bff';
export type GuideChapterId = 'workspace' | 'sdk' | 'backend-ext' | 'protocol-deploy';
export type GuideChapterView = GuideChapterId | 'all';
export type HttpMethodUpper = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE' | 'HEAD' | 'OPTIONS';
export type MethodFilterValue = 'ALL' | 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';

export const GUIDE_CHAPTER_ORDER: readonly GuideChapterId[] = [
  'workspace',
  'sdk',
  'backend-ext',
  'protocol-deploy',
];

export function normalizeApiReferenceSubView(
  raw: string | null | undefined,
  fallback: ApiReferenceSubView = 'guide',
): ApiReferenceSubView {
  const normalized = typeof raw === 'string' ? raw.trim().toLowerCase() : '';
  if (normalized === 'backend') return 'backend';
  if (normalized === 'bff') return 'bff';
  if (normalized === 'guide' || normalized === 'sdk' || normalized === 'customization') {
    return 'guide';
  }
  return fallback;
}

export function resolveApiReferenceSubViewFromSearch(
  search: string | null | undefined,
  fallback: ApiReferenceSubView = 'guide',
): ApiReferenceSubView {
  if (!search || typeof search !== 'string') return fallback;
  const rawView = new URLSearchParams(search).get('view');
  if (!rawView) return fallback;
  return normalizeApiReferenceSubView(rawView, fallback);
}

export function resolveGuideChapterFromSearch(
  search: string | null | undefined,
  fallback: GuideChapterView = 'workspace',
): GuideChapterView {
  if (!search || typeof search !== 'string') return fallback;
  const raw = new URLSearchParams(search).get('chapter')?.trim().toLowerCase() ?? '';
  if (
    raw === 'workspace' ||
    raw === 'sdk' ||
    raw === 'backend-ext' ||
    raw === 'protocol-deploy' ||
    raw === 'all'
  ) {
    return raw;
  }
  return fallback;
}

export function buildUpdatedUrlSearch(
  currentSearch: string,
  nextView: ApiReferenceSubView,
  nextChapter?: GuideChapterView,
): string {
  const params = new URLSearchParams(currentSearch);
  params.set('view', nextView);
  if (nextView === 'guide' && nextChapter) {
    params.set('chapter', nextChapter);
  } else if (nextView !== 'guide') {
    params.delete('chapter');
  }
  const qs = params.toString();
  return qs ? `?${qs}` : '';
}

export interface LocalizedCopy {
  en: string;
  'zh-CN': string;
}

export interface OpenApiParameterObject {
  $ref?: string;
  name?: string;
  in?: string;
  required?: boolean;
  description?: string;
  schema?: OpenApiSchemaObject;
  example?: unknown;
}

export interface OpenApiSchemaObject {
  $ref?: string;
  type?: string | string[];
  format?: string;
  title?: string;
  description?: string;
  enum?: unknown[];
  const?: unknown;
  default?: unknown;
  example?: unknown;
  required?: string[];
  properties?: Record<string, OpenApiSchemaObject>;
  items?: OpenApiSchemaObject;
  additionalProperties?: boolean | OpenApiSchemaObject;
  oneOf?: OpenApiSchemaObject[];
  anyOf?: OpenApiSchemaObject[];
  allOf?: OpenApiSchemaObject[];
  minLength?: number;
  maxLength?: number;
  minimum?: number;
  maximum?: number;
  minItems?: number;
  maxItems?: number;
  pattern?: string;
  nullable?: boolean;
  [key: string]: unknown;
}

export interface OpenApiMediaTypeObject {
  schema?: OpenApiSchemaObject;
  example?: unknown;
}

export interface OpenApiRequestBodyObject {
  $ref?: string;
  description?: string;
  required?: boolean;
  content?: Record<string, OpenApiMediaTypeObject>;
}

export interface OpenApiResponseObject {
  description?: string;
  content?: Record<string, OpenApiMediaTypeObject>;
}

export interface OpenApiOperationObject {
  operationId?: string;
  summary?: string;
  description?: string;
  tags?: string[];
  parameters?: OpenApiParameterObject[];
  requestBody?: OpenApiRequestBodyObject;
  responses?: Record<string, OpenApiResponseObject>;
  security?: Array<Record<string, string[]>>;
  deprecated?: boolean;
  'x-veronica-streaming'?: boolean;
}

export interface OpenApiPathItemObject {
  summary?: string;
  description?: string;
  parameters?: OpenApiParameterObject[];
  get?: OpenApiOperationObject;
  post?: OpenApiOperationObject;
  put?: OpenApiOperationObject;
  patch?: OpenApiOperationObject;
  delete?: OpenApiOperationObject;
  head?: OpenApiOperationObject;
  options?: OpenApiOperationObject;
  [key: string]: unknown;
}

export interface OpenApiDocument {
  openapi?: string;
  info?: {
    title?: string;
    version?: string;
    description?: string;
  };
  paths?: Record<string, OpenApiPathItemObject>;
  components?: {
    schemas?: Record<string, OpenApiSchemaObject>;
    parameters?: Record<string, OpenApiParameterObject>;
    securitySchemes?: Record<
      string,
      {
        type?: string;
        in?: string;
        name?: string;
        description?: string;
      }
    >;
  };
  'x-veronica-maturity'?: Record<string, unknown>;
}

export interface BffRouteCatalogEntry {
  methods: string[];
  path: string;
  group: string;
  authTier: string;
  enabled: boolean;
  summary: LocalizedCopy | string;
  upstreamMapping?: string;
}

export interface SseEventCatalogEntry {
  event: string;
  summary: LocalizedCopy | string;
}

export interface DeveloperSurfaceEntry {
  id: string;
  title: LocalizedCopy | string;
  path: string;
  summary: LocalizedCopy | string;
  snippet: string;
}

export interface DevOpenApiResponse {
  backend_openapi?: OpenApiDocument | null;
  bff_routes?: BffRouteCatalogEntry[];
  sse_events?: SseEventCatalogEntry[];
  developer_surfaces?: DeveloperSurfaceEntry[];
  effective_scope?: ApiReferenceScope;
  platform_api_enabled?: boolean;
  connector_channel_enabled?: boolean;
}

export interface ResolvedOpenApiParameter {
  name: string;
  in: string;
  required: boolean;
  description: string;
  schema?: OpenApiSchemaObject;
  example?: unknown;
}

export interface FlattenedOpenApiOperation {
  id: string;
  method: HttpMethodUpper;
  path: string;
  summary: string;
  description: string;
  tags: string[];
  parameters: ResolvedOpenApiParameter[];
  requestBody: OpenApiRequestBodyObject | null;
  responses: Record<string, OpenApiResponseObject>;
  security: Array<Record<string, string[]>>;
  streaming?: boolean;
  deprecated?: boolean;
}

export interface ResolvedSchemaProperty {
  name: string;
  required: boolean;
  node: ResolvedSchemaNode;
}

export interface ResolvedSchemaNode {
  type: string;
  format?: string;
  description?: string;
  refName?: string;
  cyclic?: boolean;
  truncated?: boolean;
  enumValues?: unknown[];
  defaultValue?: unknown;
  constraints?: string[];
  properties?: ResolvedSchemaProperty[];
  items?: ResolvedSchemaNode;
  variants?: {
    combinator: 'oneOf' | 'anyOf' | 'allOf';
    nodes: ResolvedSchemaNode[];
  };
  additionalProperties?: boolean | ResolvedSchemaNode;
}

export interface SnippetOptions {
  tenantId?: string;
  principalId?: string;
  rootSchemas?: Record<string, OpenApiSchemaObject>;
}

export interface ApiReferencePanelProps {
  scope?: ApiReferenceScope;
  tenantId?: string;
  principalId?: string;
  initialData?: DevOpenApiResponse | null;
  /** Initial sub-view (`'guide' | 'backend' | 'bff'`; defaults to `'guide'`, legacy `'sdk'` maps to `'guide'`). */
  initialSubView?: ApiReferenceSubView | 'sdk';
  /** Optional initial Customization Guide chapter (defaults to `'workspace'`). */
  initialGuideChapter?: GuideChapterView;
  /** Optional URL query string (e.g. `location.search`) for reactive `?view=` & `?chapter=` sync. */
  urlSearch?: string;
  className?: string;
}

export const OPENAPI_CLI_EXPORT_CMD = 'python3 -B -m veronica.cli export-openapi --out openapi.json';
export const MAX_SCHEMA_RESOLVE_DEPTH = 5;

const HTTP_METHODS_ORDERED: readonly HttpMethodUpper[] = [
  'GET',
  'POST',
  'PUT',
  'PATCH',
  'DELETE',
  'HEAD',
  'OPTIONS',
];

const METHOD_FILTER_OPTIONS: readonly MethodFilterValue[] = [
  'ALL',
  'GET',
  'POST',
  'PUT',
  'PATCH',
  'DELETE',
];

const MUTATING_METHODS = new Set<string>(['POST', 'PUT', 'PATCH', 'DELETE']);
const SAFE_PLACEHOLDER_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;

export const DEFAULT_DEVELOPER_SURFACES: readonly DeveloperSurfaceEntry[] = [
  {
    id: 'downstream-extension-stub',
    title: {
      en: 'Downstream Business Extensions',
      'zh-CN': '下游业务扩展入口',
    },
    path: 'apps/web/extensions/index.ts',
    summary: {
      en: 'Upgrade-safe zone for registering custom plugins, artifact views, pages, and theme or copy overrides without modifying core Studio files.',
      'zh-CN': '面向业务团队的升级安全扩展区：注册自定义插件、产物视图、页面与主题文案覆盖，避免修改 Studio 核心文件。',
    },
    snippet: [
      "import { defineStudioExtension } from '../plugins/registry.ts';",
      '',
      'export const studioExtension = defineStudioExtension({',
      '  includeStarterTemplates: true,',
      '  plugins: [/* custom plugins */],',
      '  pages: [/* custom workspace pages */],',
      '});',
    ].join('\n'),
  },
  {
    id: 'pure-ts-platform-sdk',
    title: {
      en: 'Pure TypeScript Platform SDK',
      'zh-CN': '纯 TypeScript 平台 SDK',
    },
    path: 'apps/web/sdk/index.ts',
    summary: {
      en: 'Zero-React, domain-neutral TypeScript barrel exporting BFF HTTP/SSE clients, incremental stream parsers, reducers, and UI capability manifest helpers.',
      'zh-CN': '零 React 依赖的领域无关 TypeScript 入口，导出同源 BFF HTTP/SSE 客户端、增量流式解析器、状态归约器与能力清单工具。',
    },
    snippet: [
      "import { apiJson, consumeSseStream, StructuredStreamParser } from '@/sdk';",
      '',
      "const { ok, data } = await apiJson('/api/tenant/capabilities/catalog');",
      'const parser = new StructuredStreamParser();',
    ].join('\n'),
  },
  {
    id: 'minimal-vite-spa-template',
    title: {
      en: 'Minimal Standalone Vite SPA Template',
      'zh-CN': '极简独立 Vite SPA 模板',
    },
    path: 'apps/web/templates/minimal-app/',
    summary: {
      en: 'Self-contained Vite + React starter consuming Veronica BFF cookies, CSRF headers, and SSE turn streaming directly.',
      'zh-CN': '可直接独立构建与部署的 Vite + React 极简前端模板，内置同源 BFF 会话认证、CSRF 令牌与 SSE 流式对话接入。',
    },
    snippet: [
      'cd apps/web/templates/minimal-app',
      'pnpm install',
      'VITE_BFF_ORIGIN=127.0.0.1:3000 pnpm dev',
    ].join('\n'),
  },
  {
    id: 'backend-modules-skills-cli',
    title: {
      en: 'Backend Modules, Skills & OpenAPI CLI',
      'zh-CN': '后端外部模块、技能与 OpenAPI CLI',
    },
    path: 'VERONICA_EXTRA_MODULES_DIR / veronica.cli',
    summary: {
      en: 'Mount custom governed backend modules and skill packages via environment directories, or export the live OpenAPI 3.1.0 contract offline via CLI.',
      'zh-CN': '通过环境变量挂载外部受治理模块与技能目录，或使用零依赖 CLI 离线导出完整 OpenAPI 3.1.0 契约 JSON。',
    },
    snippet: [
      'export VERONICA_EXTRA_MODULES_DIR=/path/to/custom-modules',
      'export VERONICA_EXTRA_SKILLS_DIR=/path/to/custom-skills',
      OPENAPI_CLI_EXPORT_CMD,
    ].join('\n'),
  },
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function pickLocalized(
  value: LocalizedCopy | string | null | undefined,
  locale: 'en' | 'zh-CN',
): string {
  if (!value) return '';
  if (typeof value === 'string') return value;
  return value[locale] ?? value.en ?? value['zh-CN'] ?? '';
}

function decodeJsonPointerToken(raw: string): string {
  const unescaped = raw.replace(/~1/g, '/').replace(/~0/g, '~');
  try {
    return decodeURIComponent(unescaped);
  } catch {
    return unescaped;
  }
}

function extractRefName(ref: string | undefined, prefix: string): string | null {
  if (!ref || typeof ref !== 'string' || !ref.startsWith(prefix)) return null;
  const tail = ref.slice(prefix.length);
  return tail ? decodeJsonPointerToken(tail) : null;
}

function resolveParameterObject(
  rawParam: OpenApiParameterObject,
  componentParameters: Record<string, OpenApiParameterObject>,
): ResolvedOpenApiParameter | null {
  let param = rawParam;
  if (rawParam.$ref) {
    const paramName = extractRefName(rawParam.$ref, '#/components/parameters/');
    const target = paramName ? componentParameters[paramName] : undefined;
    if (target) {
      param = {
        ...target,
        ...rawParam,
        $ref: undefined,
      };
    } else if (paramName) {
      return {
        name: paramName,
        in: 'header',
        required: Boolean(rawParam.required),
        description: rawParam.description ?? '',
        schema: rawParam.schema,
        example: rawParam.example,
      };
    }
  }
  const name = typeof param.name === 'string' ? param.name.trim() : '';
  if (!name) return null;
  const location = typeof param.in === 'string' && param.in.trim() ? param.in.trim() : 'query';
  return {
    name,
    in: location,
    required: location === 'path' ? true : Boolean(param.required),
    description: typeof param.description === 'string' ? param.description : '',
    schema: isRecord(param.schema) ? (param.schema as OpenApiSchemaObject) : undefined,
    example: param.example,
  };
}

function mergeParameters(
  pathParams: OpenApiParameterObject[] | undefined,
  opParams: OpenApiParameterObject[] | undefined,
  componentParameters: Record<string, OpenApiParameterObject>,
): ResolvedOpenApiParameter[] {
  const byKey = new Map<string, ResolvedOpenApiParameter>();
  const addList = (list: OpenApiParameterObject[] | undefined) => {
    if (!Array.isArray(list)) return;
    for (const item of list) {
      if (!isRecord(item)) continue;
      const resolved = resolveParameterObject(item as OpenApiParameterObject, componentParameters);
      if (!resolved) continue;
      byKey.set(`${resolved.in}:${resolved.name}`, resolved);
    }
  };
  addList(pathParams);
  addList(opParams);

  const locationRank: Record<string, number> = { path: 0, header: 1, query: 2, cookie: 3 };
  return Array.from(byKey.values()).sort((a, b) => {
    const locDiff = (locationRank[a.in] ?? 9) - (locationRank[b.in] ?? 9);
    if (locDiff !== 0) return locDiff;
    if (a.required !== b.required) return a.required ? -1 : 1;
    return a.name.localeCompare(b.name);
  });
}

/**
 * Flatten an OpenAPI 3.1.0 document's `paths` map into a deterministically sorted list
 * of operations with resolved `#/components/parameters/*` references.
 */
export function extractOpenApiOperations(
  schema: OpenApiDocument | null | undefined,
): FlattenedOpenApiOperation[] {
  if (!schema || !isRecord(schema.paths)) return [];
  const componentParameters = isRecord(schema.components?.parameters)
    ? (schema.components.parameters as Record<string, OpenApiParameterObject>)
    : {};

  const operations: FlattenedOpenApiOperation[] = [];
  const pathKeys = Object.keys(schema.paths).sort((a, b) => a.localeCompare(b));

  for (const pathKey of pathKeys) {
    const pathItem = schema.paths[pathKey];
    if (!isRecord(pathItem)) continue;

    for (const methodUpper of HTTP_METHODS_ORDERED) {
      const rawOp = pathItem[methodUpper.toLowerCase()];
      if (!isRecord(rawOp)) continue;
      const op = rawOp as OpenApiOperationObject;

      const tags = Array.isArray(op.tags)
        ? op.tags.filter((tag): tag is string => typeof tag === 'string' && tag.trim().length > 0)
        : [];
      const parameters = mergeParameters(
        Array.isArray(pathItem.parameters) ? (pathItem.parameters as OpenApiParameterObject[]) : undefined,
        Array.isArray(op.parameters) ? op.parameters : undefined,
        componentParameters,
      );
      const responses: Record<string, OpenApiResponseObject> = {};
      if (isRecord(op.responses)) {
        for (const [statusCode, respVal] of Object.entries(op.responses)) {
          if (isRecord(respVal)) {
            responses[statusCode] = respVal as OpenApiResponseObject;
          }
        }
      }
      const security = Array.isArray(op.security)
        ? op.security.filter((entry): entry is Record<string, string[]> => isRecord(entry))
        : [];

      operations.push({
        id: `${methodUpper} ${pathKey}`,
        method: methodUpper,
        path: pathKey,
        summary: typeof op.summary === 'string' ? op.summary : '',
        description:
          typeof op.description === 'string'
            ? op.description
            : typeof pathItem.description === 'string'
              ? pathItem.description
              : '',
        tags: tags.length > 0 ? tags : ['general'],
        parameters,
        requestBody: isRecord(op.requestBody) ? (op.requestBody as OpenApiRequestBodyObject) : null,
        responses,
        security,
        streaming: op['x-veronica-streaming'] === true,
        deprecated: op.deprecated === true,
      });
    }
  }

  return operations;
}

function formatRawSchemaType(schema: OpenApiSchemaObject): string {
  if (Array.isArray(schema.type)) {
    const parts = schema.type.filter((t): t is string => typeof t === 'string' && t.length > 0);
    return parts.length > 0 ? parts.join(' | ') : 'any';
  }
  if (typeof schema.type === 'string' && schema.type.length > 0) {
    return schema.nullable ? `${schema.type} | null` : schema.type;
  }
  if (schema.properties) return 'object';
  if (schema.items) return 'array';
  if (Array.isArray(schema.enum) && schema.enum.length > 0) return 'enum';
  if (schema.const !== undefined) return 'const';
  return 'any';
}

function extractSchemaConstraints(schema: OpenApiSchemaObject): string[] | undefined {
  const constraints: string[] = [];
  if (typeof schema.minLength === 'number') constraints.push(`minLength: ${schema.minLength}`);
  if (typeof schema.maxLength === 'number') constraints.push(`maxLength: ${schema.maxLength}`);
  if (typeof schema.minimum === 'number') constraints.push(`min: ${schema.minimum}`);
  if (typeof schema.maximum === 'number') constraints.push(`max: ${schema.maximum}`);
  if (typeof schema.minItems === 'number') constraints.push(`minItems: ${schema.minItems}`);
  if (typeof schema.maxItems === 'number') constraints.push(`maxItems: ${schema.maxItems}`);
  if (typeof schema.pattern === 'string' && schema.pattern) constraints.push(`pattern: ${schema.pattern}`);
  return constraints.length > 0 ? constraints : undefined;
}

/**
 * Cycle-safe, depth-bounded recursive OpenAPI schema resolver supporting `#/components/schemas/*`
 * `$ref` links, `oneOf` / `anyOf` / `allOf`, `items`, `properties`, and `required` sets.
 */
export function resolveSchemaNode(
  schema: OpenApiSchemaObject | null | undefined,
  rootSchemas: Record<string, OpenApiSchemaObject> = {},
  depth = 0,
  seenRefs: ReadonlySet<string> = new Set<string>(),
): ResolvedSchemaNode {
  if (!schema || !isRecord(schema)) {
    return { type: 'unknown' };
  }

  const safeDepth = Number.isFinite(depth) && depth >= 0 ? Math.floor(depth) : 0;

  if (typeof schema.$ref === 'string' && schema.$ref.length > 0) {
    const refName =
      extractRefName(schema.$ref, '#/components/schemas/') ??
      schema.$ref.replace(/^#\//, '');

    if (seenRefs.has(refName)) {
      return {
        type: refName,
        refName,
        cyclic: true,
        ...(typeof schema.description === 'string' ? { description: schema.description } : {}),
      };
    }

    if (safeDepth >= MAX_SCHEMA_RESOLVE_DEPTH) {
      return {
        type: refName,
        refName,
        truncated: true,
        ...(typeof schema.description === 'string' ? { description: schema.description } : {}),
      };
    }

    const target = rootSchemas[refName];
    if (!target || !isRecord(target)) {
      return {
        type: refName,
        refName,
        ...(typeof schema.description === 'string' ? { description: schema.description } : {}),
      };
    }

    const nextSeen = new Set(seenRefs);
    nextSeen.add(refName);
    const resolvedTarget = resolveSchemaNode(target, rootSchemas, safeDepth + 1, nextSeen);
    return {
      ...resolvedTarget,
      refName,
      description:
        typeof schema.description === 'string' && schema.description.length > 0
          ? schema.description
          : resolvedTarget.description,
    };
  }

  const baseType = formatRawSchemaType(schema);
  const constraints = extractSchemaConstraints(schema);
  const node: ResolvedSchemaNode = {
    type: baseType,
    ...(typeof schema.format === 'string' && schema.format ? { format: schema.format } : {}),
    ...(typeof schema.description === 'string' && schema.description ? { description: schema.description } : {}),
    ...(Array.isArray(schema.enum) && schema.enum.length > 0 ? { enumValues: schema.enum } : {}),
    ...(schema.const !== undefined ? { enumValues: [schema.const] } : {}),
    ...(schema.default !== undefined ? { defaultValue: schema.default } : {}),
    ...(constraints ? { constraints } : {}),
  };

  if (safeDepth >= MAX_SCHEMA_RESOLVE_DEPTH) {
    const hasNestedStructure = Boolean(
      schema.properties ||
        schema.items ||
        schema.oneOf ||
        schema.anyOf ||
        schema.allOf ||
        isRecord(schema.additionalProperties),
    );
    if (hasNestedStructure) {
      node.truncated = true;
    }
    return node;
  }

  const combinatorKey: 'oneOf' | 'anyOf' | 'allOf' | null = Array.isArray(schema.oneOf)
    ? 'oneOf'
    : Array.isArray(schema.anyOf)
      ? 'anyOf'
      : Array.isArray(schema.allOf)
        ? 'allOf'
        : null;

  if (combinatorKey) {
    const rawBranches = schema[combinatorKey] as OpenApiSchemaObject[];
    const branchNodes = rawBranches
      .filter((branch) => isRecord(branch))
      .map((branch) => resolveSchemaNode(branch, rootSchemas, safeDepth + 1, seenRefs));
    if (branchNodes.length > 0) {
      node.variants = {
        combinator: combinatorKey,
        nodes: branchNodes,
      };
      if (!schema.type) {
        if (combinatorKey === 'allOf') {
          node.type = 'object (allOf)';
        } else {
          const compactNames = branchNodes.map((b) => b.refName || b.type);
          node.type = compactNames.length <= 4 ? compactNames.join(' | ') : combinatorKey;
        }
      }
    }
  }

  if (isRecord(schema.items)) {
    node.items = resolveSchemaNode(schema.items as OpenApiSchemaObject, rootSchemas, safeDepth + 1, seenRefs);
    if (!schema.type) {
      node.type = 'array';
    }
  }

  if (isRecord(schema.properties)) {
    const requiredSet = new Set(
      Array.isArray(schema.required)
        ? schema.required.filter((entry): entry is string => typeof entry === 'string')
        : [],
    );
    node.properties = Object.entries(schema.properties).map(([propName, propSchema]) => ({
      name: propName,
      required: requiredSet.has(propName),
      node: resolveSchemaNode(propSchema, rootSchemas, safeDepth + 1, seenRefs),
    }));
    if (!schema.type) {
      node.type = 'object';
    }
  }

  if (typeof schema.additionalProperties === 'boolean') {
    node.additionalProperties = schema.additionalProperties;
  } else if (isRecord(schema.additionalProperties)) {
    node.additionalProperties = resolveSchemaNode(
      schema.additionalProperties as OpenApiSchemaObject,
      rootSchemas,
      safeDepth + 1,
      seenRefs,
    );
  }

  return node;
}

function sanitizePlaceholderId(raw: string | undefined, fallback: string): string {
  if (!raw) return fallback;
  const trimmed = raw.trim();
  return SAFE_PLACEHOLDER_ID_RE.test(trimmed) ? trimmed : fallback;
}

function formatConcreteBackendPath(pathTemplate: string, tenantPlaceholder: string): string {
  return pathTemplate.replace(/\{([A-Za-z0-9_]+)\}/g, (_match, paramName: string) => {
    if (paramName === 'tenant_id') return tenantPlaceholder;
    return `<${paramName}>`;
  });
}

function extractPrimaryRequestBodySchema(
  requestBody: OpenApiRequestBodyObject | null | undefined,
): { contentType: string; schema: OpenApiSchemaObject | null } | null {
  if (!requestBody || !isRecord(requestBody.content)) return null;
  const entries = Object.entries(requestBody.content);
  if (entries.length === 0) return null;
  const preferred =
    entries.find(([ct]) => ct.toLowerCase().includes('application/json')) ?? entries[0];
  const [contentType, media] = preferred;
  return {
    contentType,
    schema: isRecord(media?.schema) ? (media.schema as OpenApiSchemaObject) : null,
  };
}

function buildMinimalExamplePayload(
  requestBody: OpenApiRequestBodyObject | null | undefined,
  rootSchemas?: Record<string, OpenApiSchemaObject>,
): string {
  const primary = extractPrimaryRequestBodySchema(requestBody);
  if (!primary?.schema) return '{}';
  const resolved = resolveSchemaNode(primary.schema, rootSchemas ?? {}, 0, new Set());
  if (!resolved.properties || resolved.properties.length === 0) return '{}';

  const stub: Record<string, unknown> = {};
  const requiredProps = resolved.properties.filter((p) => p.required);
  const chosen = requiredProps.length > 0 ? requiredProps.slice(0, 4) : resolved.properties.slice(0, 2);

  for (const prop of chosen) {
    if (prop.node.defaultValue !== undefined) {
      stub[prop.name] = prop.node.defaultValue;
    } else if (prop.node.enumValues && prop.node.enumValues.length > 0) {
      stub[prop.name] = prop.node.enumValues[0];
    } else if (prop.node.type.startsWith('integer') || prop.node.type.startsWith('number')) {
      stub[prop.name] = 0;
    } else if (prop.node.type.startsWith('boolean')) {
      stub[prop.name] = false;
    } else if (prop.node.type.startsWith('array')) {
      stub[prop.name] = [];
    } else if (prop.node.type.startsWith('object')) {
      stub[prop.name] = {};
    } else {
      stub[prop.name] = `<${prop.name}>`;
    }
  }
  return JSON.stringify(stub);
}

function isPublicRuntimePath(op: FlattenedOpenApiOperation): boolean {
  if (
    op.path === '/health' ||
    op.path === '/ready' ||
    op.path === '/openapi.json' ||
    op.path === '/ui' ||
    op.path.startsWith('/v1/public/shares')
  ) {
    return op.security.length === 0;
  }
  return false;
}

function isPlatformOperation(op: FlattenedOpenApiOperation, scope: ApiReferenceScope): boolean {
  if (op.path.startsWith('/v1/platform')) return true;
  if (op.path.startsWith('/v1/tenants/')) return false;
  const hasPlatformSec = op.security.some((entry) =>
    Object.keys(entry).some((key) => key.toLowerCase().includes('platform')),
  );
  return hasPlatformSec || (scope === 'platform' && op.tags.includes('platform'));
}

function hasHeaderParam(op: FlattenedOpenApiOperation, headerNameLower: string): boolean {
  return op.parameters.some(
    (param) => param.in === 'header' && param.name.toLowerCase() === headerNameLower,
  );
}

/**
 * Generate an honest, zero-CDN, copyable backend cURL snippet using `${VERONICA_API_BASE_URL}`
 * and canonical Veronica `X-Veronica-Sig-Version: 2` signing headers.
 */
export function buildEndpointCurlSnippet(
  op: FlattenedOpenApiOperation,
  scope: ApiReferenceScope,
  options?: SnippetOptions,
): string {
  const tenantVal = sanitizePlaceholderId(options?.tenantId, '$TENANT_ID');
  const principalVal = sanitizePlaceholderId(options?.principalId, '$PRINCIPAL_ID');
  const concretePath = formatConcreteBackendPath(op.path, tenantVal);
  const method = op.method.toUpperCase();
  const lines: string[] = [
    `curl -sS${op.streaming ? ' -N' : ''} -X ${method} "\${VERONICA_API_BASE_URL}${concretePath}"`,
  ];

  const isPublic = isPublicRuntimePath(op);
  const isPublicHandoff = op.path.startsWith('/v1/public/handoffs');
  const isPlatform = isPlatformOperation(op, scope);

  if (isPublicHandoff) {
    lines.push('  -H "X-Veronica-Sig-Version: 2"');
    lines.push('  -H "X-Veronica-Handoff-Access: public"');
    lines.push('  -H "X-Veronica-Timestamp: <unix_ts>"');
    lines.push('  -H "X-Veronica-Nonce: <uuid>"');
    lines.push('  -H "X-Veronica-Signature: sha256:<sig_v2>"');
  } else if (isPlatform) {
    lines.push('  -H "X-Veronica-Sig-Version: 2"');
    lines.push(`  -H "X-Veronica-Principal-Id: ${principalVal}"`);
    lines.push('  -H "X-Veronica-Timestamp: <unix_ts>"');
    lines.push('  -H "X-Veronica-Nonce: <uuid>"');
    lines.push('  -H "X-Veronica-Signed-Headers: x-veronica-principal-id"');
    lines.push('  -H "X-Veronica-Signature: sha256:<sig_v2>"');
  } else if (!isPublic) {
    lines.push('  -H "X-Veronica-Sig-Version: 2"');
    lines.push(`  -H "X-Veronica-Tenant-Id: ${tenantVal}"`);
    lines.push(`  -H "X-Veronica-Principal-Id: ${principalVal}"`);
    lines.push('  -H "X-Veronica-Timestamp: <unix_ts>"');
    lines.push('  -H "X-Veronica-Nonce: <uuid>"');
    lines.push('  -H "X-Veronica-Signed-Headers: x-veronica-tenant-id;x-veronica-principal-id"');
    lines.push('  -H "X-Veronica-Signature: sha256:<sig_v2>"');
  }

  if (hasHeaderParam(op, 'x-veronica-idempotency-key')) {
    lines.push('  -H "X-Veronica-Idempotency-Key: <idempotency_key>"');
  }
  if (hasHeaderParam(op, 'if-match')) {
    lines.push('  -H \'If-Match: "<expected_revision>"\'');
  }
  if (op.streaming) {
    lines.push('  -H "Accept: text/event-stream"');
  }

  const hasBody = Boolean(op.requestBody) || (MUTATING_METHODS.has(method) && method !== 'DELETE');
  if (hasBody) {
    const payload = buildMinimalExamplePayload(op.requestBody, options?.rootSchemas);
    lines.push('  -H "Content-Type: application/json"');
    lines.push(`  -d '${payload}'`);
  }

  return lines.join(' \\\n');
}

function mapOperationToBffPath(
  op: FlattenedOpenApiOperation,
  scope: ApiReferenceScope,
): { bffPath: string; directRuntimeOnly: boolean } {
  const fillParams = (raw: string) =>
    raw.replace(/\{([A-Za-z0-9_]+)\}/g, (_m, name: string) => `<${name}>`);

  if (op.path === '/health') {
    return { bffPath: '/healthz', directRuntimeOnly: false };
  }
  if (op.path === '/openapi.json') {
    return { bffPath: `/api/dev/openapi?scope=${scope}`, directRuntimeOnly: false };
  }
  if (
    op.path === '/ready' ||
    op.path === '/metrics' ||
    op.path === '/ui' ||
    op.path.startsWith('/v1/office/')
  ) {
    return { bffPath: fillParams(op.path), directRuntimeOnly: true };
  }
  if (op.path.startsWith('/v1/platform/')) {
    const suffix = op.path.slice('/v1/platform'.length);
    return { bffPath: `/api/platform${fillParams(suffix)}`, directRuntimeOnly: false };
  }
  if (op.path === '/v1/platform') {
    return { bffPath: '/api/platform', directRuntimeOnly: false };
  }
  if (op.path.startsWith('/v1/tenants/{tenant_id}/')) {
    const suffix = op.path.slice('/v1/tenants/{tenant_id}'.length);
    const isSseRoute =
      op.streaming &&
      (suffix.endsWith('/turns/stream') || suffix.startsWith('/openai/v1/'));
    if (isSseRoute) {
      return { bffPath: `/api/stream${fillParams(suffix)}`, directRuntimeOnly: false };
    }
    return { bffPath: `/api/tenant${fillParams(suffix)}`, directRuntimeOnly: false };
  }
  if (op.path.startsWith('/v1/public/shares/')) {
    const suffix = op.path.slice('/v1/public/shares'.length);
    return { bffPath: `/api/share${fillParams(suffix)}`, directRuntimeOnly: false };
  }
  if (op.path.startsWith('/v1/public/handoffs/')) {
    const suffix = op.path.slice('/v1/public/handoffs'.length);
    return { bffPath: `/api/handoff${fillParams(suffix)}`, directRuntimeOnly: false };
  }

  const normalized = op.path.startsWith('/') ? op.path : `/${op.path}`;
  const prefix = scope === 'platform' ? '/api/platform' : '/api/tenant';
  return { bffPath: `${prefix}${fillParams(normalized)}`, directRuntimeOnly: false };
}

/**
 * Generate a same-origin browser/BFF `fetch()` snippet using session cookies and the canonical
 * `X-Studio-Csrf-Token` header for mutating calls (never exposing backend signing keys to browsers).
 */
export function buildBffFetchSnippet(
  op: FlattenedOpenApiOperation,
  scope: ApiReferenceScope,
  options?: SnippetOptions,
): string {
  const method = op.method.toUpperCase();
  const { bffPath, directRuntimeOnly } = mapOperationToBffPath(op, scope);
  const isMutating = MUTATING_METHODS.has(method);
  const hasBody = Boolean(op.requestBody) || (isMutating && method !== 'DELETE');

  if (directRuntimeOnly) {
    return [
      '// Backend runtime or protocol route (not exposed through browser BFF proxy).',
      '// Call directly from server-side services using signed credentials.',
      `// Upstream path: ${method} ${bffPath}`,
    ].join('\n');
  }

  const headerLines: string[] = [
    `    Accept: '${op.streaming ? 'text/event-stream' : 'application/json'}',`,
  ];
  if (isMutating) {
    headerLines.push("    'X-Studio-Csrf-Token': csrfToken, // from GET /api/auth/session");
  }
  if (hasBody) {
    headerLines.push("    'Content-Type': 'application/json',");
  }
  if (hasHeaderParam(op, 'x-veronica-idempotency-key')) {
    headerLines.push("    'X-Veronica-Idempotency-Key': crypto.randomUUID(),");
  }
  if (hasHeaderParam(op, 'if-match')) {
    headerLines.push('    \'If-Match\': \'"<expected_revision>"\',');
  }

  const lines: string[] = [
    `const res = await fetch('${bffPath}', {`,
    `  method: '${method}',`,
    "  credentials: 'same-origin',",
    '  headers: {',
    ...headerLines,
    '  },',
  ];

  if (hasBody) {
    const payload = buildMinimalExamplePayload(op.requestBody, options?.rootSchemas);
    lines.push(`  body: JSON.stringify(${payload}),`);
  }
  lines.push('});');

  if (op.streaming) {
    lines.push('// Parse incremental SSE events with consumeSseStream(res, onEvent) from @/sdk');
  } else {
    lines.push('const data = await res.json();');
  }

  return lines.join('\n');
}

export function buildOpenApiDownloadFilename(effectiveScope: ApiReferenceScope): string {
  return `veronica-openapi-3.1-${effectiveScope}.json`;
}

function getMethodBadgeClass(method: string): string {
  const upper = method.toUpperCase();
  if (upper === 'GET') {
    return 'border-border bg-background text-foreground/85';
  }
  if (upper === 'POST') {
    return 'border-foreground/25 bg-foreground/[0.07] text-foreground';
  }
  if (upper === 'PUT' || upper === 'PATCH') {
    return 'border-border bg-muted/65 text-foreground/90';
  }
  if (upper === 'DELETE') {
    return 'border-destructive/35 bg-destructive/8 text-destructive';
  }
  return 'border-border/70 bg-muted/40 text-muted-foreground';
}

function getStatusBadgeClass(statusCode: string): string {
  if (statusCode.startsWith('2')) {
    return 'border-foreground/20 bg-foreground/[0.06] text-foreground';
  }
  if (statusCode.startsWith('3')) {
    return 'border-border bg-muted/50 text-foreground/80';
  }
  if (statusCode.startsWith('5')) {
    return 'border-destructive/35 bg-destructive/8 text-destructive';
  }
  return 'border-border bg-muted/40 text-muted-foreground';
}

function renderFormattedPath(pathStr: string): React.ReactNode {
  const parts = pathStr.split(/(\{[A-Za-z0-9_]+\})/g);
  return parts.map((part, idx) =>
    part.startsWith('{') && part.endsWith('}') ? (
      <span key={idx} className="text-muted-foreground">
        {part}
      </span>
    ) : (
      <span key={idx}>{part}</span>
    ),
  );
}

async function copyTextToClipboard(text: string): Promise<boolean> {
  if (typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      // fall through to legacy execCommand fallback
    }
  }
  if (typeof document === 'undefined') return false;
  try {
    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.setAttribute('readonly', '');
    textarea.style.position = 'fixed';
    textarea.style.opacity = '0';
    document.body.appendChild(textarea);
    textarea.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(textarea);
    return ok;
  } catch {
    return false;
  }
}

function SchemaTreeView({
  node,
  name,
  required,
  depth = 0,
  locale,
}: {
  node: ResolvedSchemaNode;
  name?: string;
  required?: boolean;
  depth?: number;
  locale: 'en' | 'zh-CN';
}) {
  const isZh = locale === 'zh-CN';

  return (
    <div className={cn('min-w-0 text-xs', depth > 0 && 'ml-3 border-l border-border/70 pl-3')}>
      <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1 py-1">
        {name && <code className="font-mono font-medium text-foreground">{name}</code>}
        <span className="font-mono text-[11px] text-muted-foreground">
          {node.type}
          {node.format ? `<${node.format}>` : ''}
        </span>
        {node.refName && node.refName !== node.type && (
          <span className="rounded border border-border/70 bg-muted/40 px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
            {node.refName}
          </span>
        )}
        {required && (
          <span className="rounded border border-foreground/20 bg-foreground/[0.06] px-1.5 py-0.5 font-mono text-[10px] font-medium text-foreground">
            {isZh ? '必需' : 'required'}
          </span>
        )}
        {node.cyclic && (
          <span className="rounded border border-border bg-muted/60 px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
            {isZh ? '循环引用' : 'circular ref'}
          </span>
        )}
        {node.truncated && (
          <span className="rounded border border-border bg-muted/60 px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
            {isZh ? '已达展开深度上限' : 'depth limit'}
          </span>
        )}
        {node.defaultValue !== undefined && (
          <span className="font-mono text-[10px] text-muted-foreground">
            {isZh ? '默认' : 'default'}: {JSON.stringify(node.defaultValue)}
          </span>
        )}
      </div>

      {node.description && (
        <p className="pb-1 text-[11px] leading-relaxed text-muted-foreground">{node.description}</p>
      )}

      {node.enumValues && node.enumValues.length > 0 && (
        <div className="flex flex-wrap items-center gap-1 pb-1">
          <span className="font-mono text-[10px] text-muted-foreground">enum:</span>
          {node.enumValues.slice(0, 12).map((val, idx) => (
            <code
              key={idx}
              className="rounded border border-border/70 bg-muted/40 px-1.5 py-0.5 font-mono text-[10px] text-foreground/85"
            >
              {JSON.stringify(val)}
            </code>
          ))}
        </div>
      )}

      {node.constraints && node.constraints.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5 pb-1 font-mono text-[10px] text-muted-foreground">
          {node.constraints.map((c, idx) => (
            <span key={idx} className="rounded bg-muted/50 px-1.5 py-0.5">
              {c}
            </span>
          ))}
        </div>
      )}

      {node.properties && node.properties.length > 0 && (
        <div className="mt-0.5 space-y-0.5">
          {node.properties.map((prop) => (
            <SchemaTreeView
              key={prop.name}
              node={prop.node}
              name={prop.name}
              required={prop.required}
              depth={depth + 1}
              locale={locale}
            />
          ))}
        </div>
      )}

      {node.items && (
        <div className="mt-0.5">
          <SchemaTreeView
            node={node.items}
            name="items[]"
            depth={depth + 1}
            locale={locale}
          />
        </div>
      )}

      {node.variants && node.variants.nodes.length > 0 && (
        <div className="mt-1 space-y-1">
          <div className="font-mono text-[10px] uppercase tracking-wider text-muted-foreground">
            {node.variants.combinator}
          </div>
          {node.variants.nodes.map((variantNode, idx) => (
            <SchemaTreeView
              key={idx}
              node={variantNode}
              name={`#${idx + 1}`}
              depth={depth + 1}
              locale={locale}
            />
          ))}
        </div>
      )}

      {node.additionalProperties && typeof node.additionalProperties === 'object' && (
        <div className="mt-0.5">
          <SchemaTreeView
            node={node.additionalProperties}
            name="[key: string]"
            depth={depth + 1}
            locale={locale}
          />
        </div>
      )}
    </div>
  );
}

function ApiReferenceSkeleton() {
  return (
    <div data-testid="api-ref-skeleton" className="min-w-0 space-y-4">
      <div className="rounded-xl border border-border bg-card p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0 flex-1 space-y-2.5">
            <div className="h-5 w-48 animate-pulse rounded bg-muted" />
            <div className="h-3.5 w-80 max-w-full animate-pulse rounded bg-muted/70" />
            <div className="flex flex-wrap gap-2 pt-1">
              <div className="h-5 w-24 animate-pulse rounded bg-muted" />
              <div className="h-5 w-24 animate-pulse rounded bg-muted" />
              <div className="h-5 w-20 animate-pulse rounded bg-muted" />
              <div className="h-5 w-20 animate-pulse rounded bg-muted" />
            </div>
          </div>
          <div className="flex gap-2">
            <div className="h-7 w-28 animate-pulse rounded bg-muted" />
            <div className="h-7 w-24 animate-pulse rounded bg-muted" />
            <div className="h-7 w-16 animate-pulse rounded bg-muted" />
          </div>
        </div>
      </div>

      <div className="h-9 w-96 max-w-full animate-pulse rounded-lg bg-muted/70" />

      <div className="divide-y divide-border/70 rounded-xl border border-border bg-card">
        {[0, 1, 2, 3, 4].map((idx) => (
          <div key={idx} className="flex items-center gap-3 px-4 py-3.5">
            <div className="h-5 w-14 shrink-0 animate-pulse rounded bg-muted" />
            <div className="h-4 flex-1 animate-pulse rounded bg-muted/70" />
            <div className="hidden h-4 w-40 animate-pulse rounded bg-muted/50 sm:block" />
          </div>
        ))}
      </div>
    </div>
  );
}

const GUIDE_SNIPPET_EXTENSION_INDEX = [
  '// --- 1) apps/web/extensions/contractPlugin.tsx (JSX plugin & fullscreen page) ---',
  "import { resolveLocalizedText, type StudioPlugin } from '../plugins/registry.ts';",
  "import type { ExtensionPageSearchParams, StudioPageSessionSummary } from '../lib/workspace/studioPluginHost.ts';",
  '',
  'export const contractReviewPlugin: StudioPlugin = {',
  "  id: 'plugin.acme-contract',",
  "  name: { 'zh-CN': '合同审查工作台', en: 'Contract Review Studio' },",
  "  description: { 'zh-CN': '结构化条款核查与流式审阅面板', en: 'Structured clause audit and live review canvas' },",
  "  structuredStreamLanguages: ['acme-contract-jsonl'],",
  '  skills: [',
  '    {',
  "      id: 'skill.acme.contract-review',",
  "      name: { 'zh-CN': '合同风控审查', en: 'Contract Risk Review' },",
  "      description: { 'zh-CN': '按条款维度输出风险等级与修订建议', en: 'Analyze clauses with risk levels and redlines' },",
  "      category: 'governance',",
  "      slashCommand: '/review',",
  "      intentKeywords: ['contract', 'clause', 'redline', '合同', '条款'],",
  '      starterPrompts: [',
  "        { 'zh-CN': '请审查这份 SaaS 采购合同的赔偿上限与终止条款', en: 'Review liability cap and termination clauses in this MSA' },",
  '      ],',
  "      outputHint: 'Emit fenced acme-contract-jsonl records ending with {\"op\":\"commit\"}.',",
  '    },',
  '  ],',
  '  workspacePanels: [',
  '    {',
  "      id: 'panel.acme-contract-inspector',",
  "      label: { 'zh-CN': '条款审查画布', en: 'Clause Inspector' },",
  "      permission: 'agent:turn:execute',",
  "      placement: 'primary',",
  '      keepAlive: true,',
  "      subscribedArtifactLanguages: ['acme-contract-jsonl'],",
  '      render: ({ sessionId, locale, liveArtifacts, host }) => {',
  "        const streamMode = host?.view.streamMode ?? 'unknown';",
  '        const activeDocCount = liveArtifacts?.length ?? 0;',
  '        const handleSaveDraft = async () => {',
  '          if (!host?.workspace) return;',
  "          const existing = await host.workspace.getDocument('contract-draft');",
  "          await host.workspace.saveDocument('contract-draft', {",
  "            documentType: 'acme.contract_review',",
  '            expectedRevision: existing?.revision ?? 0,',
  '            idempotencyKey: `save-${sessionId}-${Date.now()}`,',
  "            ifMatch: existing?.etag ?? '\"0\"',",
  '            payload: { activeDocCount, streamMode },',
  '          });',
  '        };',
  '        const handleRequestApproval = async () => {',
  '          await host?.actions.requestAction?.({',
  "            actionType: 'export.contract_redline',",
  '            idempotencyKey: `act-${sessionId}-${Date.now()}`,',
  '            requiresApproval: true,',
  "            payload: { format: 'docx' },",
  '          });',
  '        };',
  '        return (',
  '          <div className="space-y-2 p-3 text-xs">',
  "            <div>{resolveLocalizedText({ 'zh-CN': '实时流模式', en: 'Stream mode' }, locale)}: {streamMode}</div>",
  '            <button type="button" onClick={() => void handleSaveDraft()}>Save CAS Draft</button>',
  '            <button type="button" onClick={() => void handleRequestApproval()}>Request Governed Export</button>',
  '          </div>',
  '        );',
  '      },',
  '    },',
  '  ],',
  '};',
  '',
  'export function renderContractOpsPage(ctx: {',
  '  sessionSummary?: StudioPageSessionSummary;',
  '  searchParams?: ExtensionPageSearchParams;',
  "  locale: 'en' | 'zh-CN';",
  '}) {',
  '  return (',
  '    <section className="p-6 text-xs">',
  '      {/* sessionSummary omits csrfToken and tenantId; re-authorize all backend fetches */}',
  "      <h1>{resolveLocalizedText({ 'zh-CN': '操作主体', en: 'Principal' }, ctx.locale)}: {ctx.sessionSummary?.principalId}</h1>",
  "      <p>Session: {ctx.searchParams?.sessionId ?? 'none'}</p>",
  '    </section>',
  '  );',
  '}',
  '',
  '// --- 2) apps/web/extensions/index.ts (clean .ts entrypoint, zero JSX) ---',
  "import { defineStudioExtension } from '../plugins/registry.ts';",
  "import { contractReviewPlugin, renderContractOpsPage } from './contractPlugin.tsx';",
  '',
  'export const studioExtension = defineStudioExtension({',
  '  branding: {',
  "    productName: 'Acme Governed Workspace',",
  "    tagline: 'Multi-Tenant Governed Agent Studio',",
  "    logoText: 'A',",
  "    accentColor: 'var(--foreground)',",
  "    accentMuted: 'var(--muted)',",
  '  },',
  '  includeStarterTemplates: true,',
  "  disabledStarterSkillIds: ['skill.template.deck'],",
  '  plugins: [contractReviewPlugin],',
  '  pages: [',
  '    {',
  "      slug: 'contract-ops',",
  "      title: { 'zh-CN': '合同交付中心', en: 'Contract Operations' },",
  "      description: { 'zh-CN': '挂载在 /ext/contract-ops 的全屏工作台', en: 'Fullscreen workspace at /ext/contract-ops' },",
  "      permission: 'agent:grant:read',",
  "      layout: 'fullscreen-studio',",
  '      showInNav: true,',
  '      render: renderContractOpsPage,',
  '    },',
  '  ],',
  "  themeTokens: { '--studio-accent': 'var(--foreground)' },",
  '  i18nOverrides: {',
  "    'zh-CN': {",
  "      'shell.subtitle': 'Acme 受治理智能体工作台',",
  "      'catalog.module.workspace_search_module.name': '企业知识库检索',",
  '    },',
  '    en: {',
  "      'shell.subtitle': 'Acme Governed Agent Workspace',",
  "      'catalog.module.workspace_search_module.name': 'Enterprise Knowledge Search',",
  '    },',
  '  },',
  '});',
].join('\n');

const GUIDE_SNIPPET_EXTENSION_POLICY = [
  '// apps/web/extensions/policy.ts',
  '// Pure TypeScript only (zero React, JSX, or DOM imports): shared by BFF routes and Studio UI.',
  '// Always merged additively on top of upstream DEFAULT_HITL_APPROVAL_TOOLS.',
  'export const EXTENSION_HITL_APPROVAL_TOOLS: readonly string[] = [',
  "  'invoice_audit_module',",
  "  'contract_publish_module',",
  '];',
].join('\n');

const GUIDE_SNIPPET_LOCALIZED_TEXT = [
  "import type { LocalizedText, StudioPlugin } from '../plugins/registry.ts';",
  '',
  '// Style A: Bilingual or multi-locale object (automatic fallback: zh-CN -> zh -> default -> en)',
  'const bilingualName: LocalizedText = {',
  "  'zh-CN': '发票合规核验',",
  "  en: 'Invoice Compliance Audit',",
  "  default: 'Invoice Compliance Audit',",
  '};',
  '',
  '// Style B: Zero-i18n plain string — works out of the box with no translation files required!',
  'const plainCustomPlugin: StudioPlugin = {',
  "  id: 'plugin.my-tool',",
  "  name: 'My Tool',",
  "  description: 'Internal team helper without extra locale boilerplate.',",
  '};',
  '',
  '// Style C: Downstream enterprise override (Tier 1) — relabel any built-in or third-party entry',
  '// Key pattern: catalog.<kind>.<id>.name  |  catalog.<kind>.<id>.description',
  '// <kind> = module | skill | sandbox_profile | extension',
  'const i18nOverrides = {',
  "  'zh-CN': {",
  "    'catalog.module.echo_governed_module.name': '连通性回显检查',",
  "    'catalog.skill.deep-research.name': '行业深度尽调',",
  "    'catalog.sandbox_profile.browser.name': '受控云端浏览器',",
  "    'catalog.extension.plugin.my-tool.name': '财务内部助手',",
  '  },',
  '  en: {',
  "    'catalog.module.echo_governed_module.name': 'Connectivity Echo Check',",
  "    'catalog.skill.deep-research.name': 'Executive Deep Due Diligence',",
  '  },',
  '};',
].join('\n');

const GUIDE_SNIPPET_MINIMAL_APP_CLI = [
  '# 1. Copy the standalone Vite 8 + React 19 starter outside upstream Studio core',
  'cp -r apps/web/templates/minimal-app my-veronica-app',
  'cd my-veronica-app && pnpm install',
  '',
  '# 2. Point Vite dev proxy (changeOrigin: false) at your running Veronica BFF',
  'VERONICA_BFF_URL="$VERONICA_BFF_ORIGIN" pnpm dev',
  '',
  '# 3. Typecheck, build, and mount dist/ into the standalone BFF while keeping /tenant and /admin turnkey',
  'pnpm typecheck && pnpm build',
  'BFF_STUDIO_DIST_DIR="$PWD/dist" \\',
  'BFF_TENANT_CONSOLE_DIST_DIR="/srv/veronica/dist/tenant-console" \\',
  'BFF_CONTROL_PLANE_DIST_DIR="/srv/veronica/dist/control-plane" \\',
  'node /srv/veronica/apps/web/server/standalone/cli.ts',
].join('\n');

const GUIDE_SNIPPET_TS_SDK = [
  '// Pure TypeScript platform SDK (apps/web/sdk/index.ts): zero React, zero Router, zero vertical packs',
  'import {',
  '  apiJson,',
  '  consumeSseStream,',
  '  fetchRuntimeConfig,',
  '  parseOfficialPluginPackSelection,',
  '  reduceStructuredDocumentSnapshots,',
  '  resolveAuthorizedStudioCapabilities,',
  '  resolveCatalogEntryDisplay,',
  '  StructuredStreamParser,',
  "} from '@/sdk';",
  '',
  '// 1. Fetch non-secret runtime flags (preview origin, platformApiEnabled, controlPlaneUrl)',
  'const runtimeConfig = await fetchRuntimeConfig();',
  '',
  '// 2. Parse build-time optional plugin pack allowlist (fail-closed on unknown pack IDs)',
  "const packs = parseOfficialPluginPackSelection('wechat-article,xiaohongshu-note');",
  '',
  '// 3. Resolve fail-closed authorized Studio capabilities against live tenant/app policy & RBAC',
  'const authorized = resolveAuthorizedStudioCapabilities({',
  '  config: studioConfig,',
  "  policyStatus: 'ready',",
  '  uiPolicy: livePolicy,',
  '  rbacEnabled: true,',
  "  tenantPermissions: new Set(['agent:turn:execute']),",
  '  platformPermissions: new Set(),',
  '});',
  '',
  '// 4. Resolve 4-tier localized catalog display (works with overrides, LocalizedText, or plain IDs)',
  'const modDisplay = resolveCatalogEntryDisplay({',
  "  kind: 'module',",
  "  id: 'workspace_search_module',",
  "  locale: 'zh-CN',",
  '  overrides: activeI18nOverrides,',
  '});',
  '',
  '// 5. Call same-origin BFF APIs with CSRF + pipe SSE text_delta into incremental CoW parser',
  "const session = await apiJson<{ session_id: string }>('/api/tenant/agent/sessions', {",
  "  method: 'POST',",
  '  csrfToken,',
  "  body: { grant_id: 'grant-studio-1' },",
  '});',
  '',
  "const parser = new StructuredStreamParser(new Set(['acme-contract-jsonl']));",
  'const streamRes = await fetch(`/api/stream/agent/sessions/${session.data.session_id}/turns/stream`, {',
  "  method: 'POST',",
  "  credentials: 'same-origin',",
  '  headers: {',
  "    Accept: 'text/event-stream',",
  "    'Content-Type': 'application/json',",
  "    'X-Studio-Csrf-Token': csrfToken,",
  '  },',
  "  body: JSON.stringify({ prompt: 'Audit clause 7 liability cap' }),",
  '});',
  'await consumeSseStream(streamRes, (ev) => {',
  "  if (ev.event === 'text_delta' && typeof ev.payload.delta === 'string') {",
  '    parser.push(ev.payload.delta);',
  '    const state = reduceStructuredDocumentSnapshots(toSnapshots(parser.getArtifacts()), myDocAdapter);',
  '    renderPreview(state.activeDocument, state.status, runtimeConfig.platformApiEnabled, packs.enabledPackIds, authorized.ready, modDisplay.label);',
  '  }',
  '});',
].join('\n');

const GUIDE_SNIPPET_MODULE_LAYOUT = [
  '# External governed module directory (never modify upstream modules/)',
  'extensions/modules/',
  '└── invoice_audit_module/',
  '    ├── manifest.json',
  '    └── module.py',
  '',
  '# Mount one or more colon-separated module roots into Veronica runtime',
  'export VERONICA_EXTRA_MODULES_DIR="/opt/veronica/extensions/modules"',
  '',
  '# Admit after SHA-256 verification (or click "Admit" in Tenant Console -> /tenant/modules)',
  'curl -sS -X POST "${VERONICA_API_BASE_URL}/v1/tenants/$TENANT_ID/modules/invoice_audit_module/admit" \\',
  '  -H "X-Veronica-Sig-Version: 2" \\',
  '  -H "X-Veronica-Tenant-Id: $TENANT_ID" \\',
  '  -H "X-Veronica-Principal-Id: $PRINCIPAL_ID" \\',
  '  -H "X-Veronica-Signed-Headers: x-veronica-principal-id,x-veronica-tenant-id" \\',
  '  -H "X-Veronica-Timestamp: <unix_ts>" \\',
  '  -H "X-Veronica-Nonce: <uuid>" \\',
  '  -H "X-Veronica-Signature: sha256:<sig_v2>" \\',
  '  -H "Content-Type: application/json" -d \'{}\'',
].join('\n');

const GUIDE_SNIPPET_MODULE_MANIFEST = [
  '{',
  '  "format": "veronica-module-manifest-v1",',
  '  "module_id": "invoice-audit-module",',
  '  "version": "0.1.0",',
  '  "entrypoint": "module.py",',
  '  "entrypoint_sha256": "sha256:<64-hex-sha256-of-module-py>",',
  '  "dependency_ids": [],',
  '  "prototype_only": true,',
  '  "display_name": "Invoice Audit",',
  '  "display_name_i18n": {',
  '    "zh-CN": "发票合规审计",',
  '    "en": "Invoice Compliance Audit"',
  '  },',
  '  "description": "Validate invoice totals, tax rates, and policy thresholds.",',
  '  "description_i18n": {',
  '    "zh-CN": "校验发票金额、税率与费用审批阈值。",',
  '    "en": "Validate invoice totals, tax rates, and policy thresholds."',
  '  },',
  '  "side_effect_level": "read_only",',
  '  "annotations": {',
  '    "title": "Invoice Audit",',
  '    "readOnlyHint": true,',
  '    "destructiveHint": false,',
  '    "idempotentHint": true,',
  '    "openWorldHint": false',
  '  },',
  '  "input_schema": {',
  '    "type": "object",',
  '    "properties": {',
  '      "invoice_id": { "type": "string", "minLength": 1, "maxLength": 64 }',
  '    },',
  '    "required": ["invoice_id"],',
  '    "additionalProperties": false',
  '  },',
  '  "manifest_digest": "sha256:<64-hex-canonical-manifest-digest>"',
  '}',
].join('\n');

const GUIDE_SNIPPET_EXTERNAL_SKILL = [
  '# Directory structure (mandatory ext.<namespace>.<name> prefix prevents shadowing built-in skills)',
  'my-skills/',
  '├── registry.json',
  '└── ext.acme.contract-review/',
  '    ├── manifest.json',
  '    ├── SKILL.md',
  '    └── template.md',
  '',
  '# --- ext.acme.contract-review/SKILL.md ---',
  '---',
  'name: ext.acme.contract-review',
  'version: 1.0.0',
  'display_name: Contract Review',
  'display_name_i18n:',
  '  zh-CN: 合同条款审查',
  '  en: Contract Clause Review',
  'description: Produce a structured risk register and redline checklist.',
  'description_i18n:',
  '  zh-CN: 输出结构化风险台账与修订核查清单。',
  '  en: Produce a structured risk register and redline checklist.',
  'requires:',
  '  - present_files',
  '  - sandbox_write_file',
  '---',
  '',
  '# ext.acme.contract-review',
  '1. Verify governing law, indemnity cap, and termination notice periods.',
  '2. Emit risk_register.md and redlines.json, then verify before calling present_files.',
  '',
  '# --- Deployment trust-anchor pinning (both env vars required; fail-closed on mismatch) ---',
  'export VERONICA_EXTRA_SKILLS_DIR="/opt/veronica/my-skills"',
  'export VERONICA_EXTRA_SKILLS_CATALOG_DIGEST="$(sha256sum /opt/veronica/my-skills/registry.json | awk \'{print $1}\')"',
].join('\n');

const GUIDE_SNIPPET_OPENAPI_EXPORT = [
  '# Export formatted OpenAPI 3.1.0 contract offline (zero external Python dependencies)',
  'PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.json',
  '',
  '# Export compact JSON for CI schema diffing or SDK codegen pipelines',
  'PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --compact > openapi.compact.json',
].join('\n');

const GUIDE_SNIPPET_OPENAI_DIRECT = [
  '// Server-side headless OpenAI SDK integration signed with canonical X-Veronica-Sig-Version: 2',
  "import OpenAI from 'openai';",
  "import { resolveSignerFromEnv, signVeronicaV2Headers } from './apps/web/server/veronica/signer.ts';",
  '',
  'const signer = resolveSignerFromEnv(process.env); // VERONICA_ED25519_* or VERONICA_INTERSERVICE_SECRET',
  'const apiBase = process.env.VERONICA_API_BASE_URL!; // e.g. internal Veronica runtime origin',
  "const tenantId = process.env.VERONICA_TENANT_ID ?? 'acme';",
  "const principalId = process.env.VERONICA_PRINCIPAL_ID ?? 'svc-backend';",
  "const grantId = process.env.VERONICA_GRANT_ID ?? 'grant-studio-1';",
  '',
  'const client = new OpenAI({',
  "  apiKey: 'veronica-sig-v2-signed',",
  '  baseURL: `${apiBase}/v1/tenants/${encodeURIComponent(tenantId)}/openai/v1`,',
  '  fetch: async (url, init = {}) => {',
  '    const parsed = new URL(typeof url === "string" ? url : url.toString());',
  "    const method = (init.method ?? 'GET').toUpperCase();",
  "    const bodyStr = typeof init.body === 'string' ? init.body : '';",
  '    const signed = signVeronicaV2Headers(signer, {',
  '      method,',
  '      path: `${parsed.pathname}${parsed.search}`,',
  '      body: bodyStr,',
  '      boundHeaders: {',
  "        'X-Veronica-Tenant-Id': tenantId,",
  "        'X-Veronica-Principal-Id': principalId,",
  "        'X-Veronica-Grant-Id': grantId,",
  '      },',
  '    });',
  '    return globalThis.fetch(url, {',
  '      ...init,',
  '      headers: { ...(init.headers as Record<string, string>), ...signed },',
  '    });',
  '  },',
  '});',
  '',
  '// Supports /openai/v1/models, /openai/v1/chat/completions (sync & SSE), and /openai/v1/responses',
  'const models = await client.models.list();',
  'const stream = await client.chat.completions.create({',
  "  model: models.data[0]?.id ?? 'gpt-4o-mini',",
  '  stream: true,',
  "  messages: [{ role: 'user', content: 'Summarize tenant audit posture.' }],",
  '});',
  'for await (const chunk of stream) {',
  "  process.stdout.write(chunk.choices[0]?.delta?.content ?? '');",
  '}',
].join('\n');

const GUIDE_SNIPPET_SIGV2_SPEC = [
  '# Required Wire Headers (60s timestamp window + anti-replay nonce; server-to-server only)',
  'X-Veronica-Sig-Version: 2',
  'X-Veronica-Signed-Headers: x-veronica-principal-id,x-veronica-tenant-id',
  'X-Veronica-Timestamp: <unix_seconds>',
  'X-Veronica-Nonce: <unique_hex_or_uuid>',
  '# Plus either HMAC-SHA256 (X-Veronica-Signature: sha256:<hex>) or Ed25519 (X-Veronica-Key-Id + X-Veronica-Ed25519-Signature)',
  '',
  '# Canonical Signing Input — HMAC-SHA256 (newline-delimited UTF-8)',
  'veronica-hmac-req-v2',
  '<UPPERCASE_METHOD>',
  '<PATH_INCLUDING_QUERY>',
  '<UNIX_TIMESTAMP_SECONDS>',
  '<UNIQUE_NONCE_HEX>',
  '<SHA256_HEX_OF_RAW_BODY_BYTES>',
  'x-veronica-principal-id:<principal_id>',
  'x-veronica-sig-version:2',
  'x-veronica-signed-headers:x-veronica-principal-id,x-veronica-tenant-id',
  'x-veronica-tenant-id:<tenant_id>',
  '',
  '# Canonical Signing Input — Ed25519 (newline-delimited UTF-8)',
  'veronica-ed25519-req-v2',
  '<KEY_ID>',
  '<UPPERCASE_METHOD>',
  '<PATH_INCLUDING_QUERY>',
  '<UNIX_TIMESTAMP_SECONDS>',
  '<UNIQUE_NONCE_HEX>',
  '<SHA256_HEX_OF_RAW_BODY_BYTES>',
  '<sorted lowercase bound header k:v lines...>',
].join('\n');

const GUIDE_SNIPPET_SPLIT_ORIGIN_DEPLOY = [
  '# Profile A — Co-Hosted Single Origin (all 4 SPAs behind one standalone Node 26 BFF)',
  'BFF_STUDIO_DIST_DIR=apps/web/dist/studio',
  'BFF_TENANT_CONSOLE_DIST_DIR=apps/web/dist/tenant-console',
  'BFF_CONTROL_PLANE_DIST_DIR=apps/web/dist/control-plane',
  'BFF_PUBLIC_SURFACES_DIST_DIR=apps/web/dist/public-surfaces',
  'BFF_ENABLE_PLATFORM_API=1',
  '',
  '# Profile B — Split-Origin Customer Edge (public/customer VPC; hard-blocks /api/platform/* with 403)',
  'BFF_ENABLE_PLATFORM_API=0',
  'VITE_TENANT_CONSOLE_BASE=/',
  'BFF_STUDIO_DIST_DIR=/srv/dist/studio',
  'BFF_TENANT_CONSOLE_DIST_DIR=/srv/dist/tenant-console',
  'BFF_PUBLIC_SURFACES_DIST_DIR=/srv/dist/public-surfaces',
  '',
  '# Profile C — Split-Origin Internal Platform Ops Plane (VPN / mTLS only)',
  'BFF_ENABLE_PLATFORM_API=1',
  'VITE_CONTROL_PLANE_BASE=/',
  'BFF_CONTROL_PLANE_DIST_DIR=/srv/dist/control-plane',
].join('\n');

function GuideCodeBlock({
  copyId,
  title,
  language,
  code,
  copiedKey,
  onCopy,
  isZh,
}: {
  copyId: string;
  title: string;
  language: string;
  code: string;
  copiedKey: string | null;
  onCopy: (key: string, text: string, labelZh: string, labelEn: string) => Promise<void>;
  isZh: boolean;
}) {
  const isCopied = copiedKey === copyId;
  return (
    <div className="min-w-0 overflow-hidden rounded-lg border border-border bg-muted/25">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border/70 bg-muted/40 px-3 py-2">
        <div className="flex min-w-0 items-center gap-2">
          <code className="truncate font-mono text-[11px] font-medium text-foreground">{title}</code>
          <span className="shrink-0 rounded border border-border bg-background px-1.5 py-0.5 font-mono text-[10px] uppercase text-muted-foreground">
            {language}
          </span>
        </div>
        <Button
          type="button"
          variant="outline"
          size="xs"
          onClick={() => void onCopy(copyId, code, ` ${title}`, title)}
          className="h-6 shrink-0 gap-1 px-2 text-[11px] transition-colors"
        >
          {isCopied ? (
            <Check className="size-3 shrink-0" aria-hidden="true" />
          ) : (
            <Copy className="size-3 shrink-0" aria-hidden="true" />
          )}
          <span>{isCopied ? (isZh ? '已复制' : 'Copied') : isZh ? '复制代码' : 'Copy'}</span>
        </Button>
      </div>
      <pre className="min-w-0 overflow-x-auto bg-background px-3.5 py-3 font-mono text-xs leading-relaxed text-foreground">
        <code>{code}</code>
      </pre>
    </div>
  );
}

/**
 * Built-in monochrome Customization & API panel shared between Tenant Console (`scope="tenant"`)
 * and Platform Control Plane (`scope="platform"`). Consumes `GET /api/dev/openapi?scope=<scope>`
 * with zero external CDNs, `?view=backend|bff|guide` URL sync, and strict bundle isolation.
 */
export function ApiReferencePanel({
  scope = 'tenant',
  tenantId,
  principalId,
  initialData = null,
  initialSubView = 'guide',
  initialGuideChapter = 'workspace',
  urlSearch,
  className,
}: ApiReferencePanelProps) {
  const { locale } = useI18n();
  const isZh = locale === 'zh-CN';
  const isZhRef = useRef(isZh);
  isZhRef.current = isZh;

  const fallbackSubView = normalizeApiReferenceSubView(initialSubView, 'guide');
  const getRuntimeSearch = () =>
    urlSearch !== undefined ? urlSearch : typeof window !== 'undefined' ? window.location.search : '';

  const [data, setData] = useState<DevOpenApiResponse | null>(initialData);
  const [loading, setLoading] = useState<boolean>(initialData === null);
  const [error, setError] = useState<string | null>(null);

  const [subView, setSubView] = useState<ApiReferenceSubView>(() =>
    resolveApiReferenceSubViewFromSearch(getRuntimeSearch(), fallbackSubView),
  );
  const [guideChapter, setGuideChapter] = useState<GuideChapterView>(() =>
    resolveGuideChapterFromSearch(getRuntimeSearch(), initialGuideChapter),
  );
  const [searchQuery, setSearchQuery] = useState('');
  const [methodFilter, setMethodFilter] = useState<MethodFilterValue>('ALL');
  const [tagFilter, setTagFilter] = useState<string>('ALL');
  const [expandedOpIds, setExpandedOpIds] = useState<Record<string, boolean>>({});
  const [snippetTabByOp, setSnippetTabByOp] = useState<Record<string, 'curl' | 'bff'>>({});
  const [schemasExpanded, setSchemasExpanded] = useState(false);
  const [expandedSchemaName, setExpandedSchemaName] = useState<string | null>(null);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  const copiedTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const skipInitialFetchRef = useRef<boolean>(initialData !== null);
  const prevUrlSearchRef = useRef<string | undefined>(urlSearch);

  const syncBrowserQuery = useCallback(
    (nextView: ApiReferenceSubView, nextChapter?: GuideChapterView) => {
      if (typeof window === 'undefined' || typeof window.history?.replaceState !== 'function') {
        return;
      }
      const nextSearch = buildUpdatedUrlSearch(window.location.search, nextView, nextChapter);
      if (nextSearch === window.location.search) return;
      const nextUrl = `${window.location.pathname}${nextSearch}${window.location.hash}`;
      window.history.replaceState(window.history.state, '', nextUrl);
    },
    [],
  );

  const selectSubView = useCallback(
    (nextView: ApiReferenceSubView) => {
      setSubView(nextView);
      syncBrowserQuery(nextView, nextView === 'guide' ? guideChapter : undefined);
    },
    [guideChapter, syncBrowserQuery],
  );

  const selectGuideChapter = useCallback(
    (nextChapter: GuideChapterView) => {
      setGuideChapter(nextChapter);
      syncBrowserQuery('guide', nextChapter);
    },
    [syncBrowserQuery],
  );

  useEffect(() => {
    if (urlSearch === undefined || urlSearch === prevUrlSearchRef.current) return;
    prevUrlSearchRef.current = urlSearch;
    const params = new URLSearchParams(urlSearch);
    if (params.has('view')) {
      setSubView(resolveApiReferenceSubViewFromSearch(urlSearch, fallbackSubView));
    }
    if (params.has('chapter')) {
      setGuideChapter(resolveGuideChapterFromSearch(urlSearch, initialGuideChapter));
    }
  }, [urlSearch, fallbackSubView, initialGuideChapter]);

  useEffect(() => {
    if (typeof window === 'undefined') return;
    const onPopState = () => {
      const search = window.location.search;
      setSubView(resolveApiReferenceSubViewFromSearch(search, fallbackSubView));
      setGuideChapter(resolveGuideChapterFromSearch(search, initialGuideChapter));
    };
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, [fallbackSubView, initialGuideChapter]);

  const loadCatalog = useCallback(async () => {
    safeAbort(abortRef.current);
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    setLoading(true);
    setError(null);
    try {
      const res = await apiJson<DevOpenApiResponse>(
        `/api/dev/openapi?scope=${encodeURIComponent(scope)}`,
        { signal: ctrl.signal },
      );
      if (ctrl.signal.aborted) return;
      if (res.ok && res.data && typeof res.data === 'object') {
        setData(res.data);
        setError(null);
      } else {
        const msg =
          res.error ||
          (isZhRef.current
            ? '加载 API 参考目录失败，请确认运行时与 BFF 服务可用。'
            : 'Failed to load API reference catalog.');
        setError(msg);
      }
    } finally {
      if (!ctrl.signal.aborted) {
        setLoading(false);
      }
    }
  }, [scope]);

  useEffect(() => {
    if (skipInitialFetchRef.current) {
      skipInitialFetchRef.current = false;
      return;
    }
    void loadCatalog();
    return () => {
      safeAbort(abortRef.current);
    };
  }, [loadCatalog]);

  useEffect(() => {
    return () => {
      if (copiedTimerRef.current !== null) {
        clearTimeout(copiedTimerRef.current);
      }
    };
  }, []);

  const handleCopy = useCallback(
    async (key: string, text: string, labelZh: string, labelEn: string) => {
      const ok = await copyTextToClipboard(text);
      if (!ok) {
        toast.error(isZh ? '复制失败，请手动选中复制' : 'Clipboard unavailable; copy manually');
        return;
      }
      setCopiedKey(key);
      if (copiedTimerRef.current !== null) {
        clearTimeout(copiedTimerRef.current);
      }
      copiedTimerRef.current = setTimeout(() => {
        setCopiedKey((curr) => (curr === key ? null : curr));
      }, 1800);
      toast.success(isZh ? `已复制${labelZh}` : `Copied ${labelEn}`);
    },
    [isZh],
  );

  const effectiveScope: ApiReferenceScope =
    data?.effective_scope === 'platform' || data?.effective_scope === 'tenant'
      ? data.effective_scope
      : scope;
  const platformApiEnabled = data?.platform_api_enabled ?? effectiveScope === 'platform';
  const connectorChannelEnabled = data?.connector_channel_enabled ?? false;
  const backendOpenApi = data?.backend_openapi ?? null;
  const openApiVersion =
    typeof backendOpenApi?.openapi === 'string' && backendOpenApi.openapi.trim()
      ? backendOpenApi.openapi.trim()
      : '3.1.0';
  const rootSchemas = useMemo<Record<string, OpenApiSchemaObject>>(
    () => (isRecord(backendOpenApi?.components?.schemas) ? backendOpenApi.components.schemas : {}),
    [backendOpenApi],
  );
  const schemaNames = useMemo(() => Object.keys(rootSchemas).sort((a, b) => a.localeCompare(b)), [rootSchemas]);
  const operations = useMemo(() => extractOpenApiOperations(backendOpenApi), [backendOpenApi]);

  const tagCounts = useMemo(() => {
    const counts = new Map<string, number>();
    for (const op of operations) {
      for (const tag of op.tags) {
        counts.set(tag, (counts.get(tag) ?? 0) + 1);
      }
    }
    return Array.from(counts.entries()).sort((a, b) => a[0].localeCompare(b[0]));
  }, [operations]);

  const filteredOperations = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return operations.filter((op) => {
      if (methodFilter !== 'ALL' && op.method !== methodFilter) return false;
      if (tagFilter !== 'ALL' && !op.tags.includes(tagFilter)) return false;
      if (!q) return true;
      return (
        op.path.toLowerCase().includes(q) ||
        op.method.toLowerCase().includes(q) ||
        op.summary.toLowerCase().includes(q) ||
        op.description.toLowerCase().includes(q) ||
        op.tags.some((tag) => tag.toLowerCase().includes(q))
      );
    });
  }, [operations, methodFilter, tagFilter, searchQuery]);

  const bffRoutes = useMemo<BffRouteCatalogEntry[]>(
    () => (Array.isArray(data?.bff_routes) ? data.bff_routes : []),
    [data],
  );
  const sseEvents = useMemo<SseEventCatalogEntry[]>(
    () => (Array.isArray(data?.sse_events) ? data.sse_events : []),
    [data],
  );

  const handleDownloadOpenApi = useCallback(() => {
    if (!backendOpenApi) {
      toast.error(isZh ? '暂无可下载的 OpenAPI 契约' : 'No OpenAPI specification available to download');
      return;
    }
    if (typeof document === 'undefined' || typeof URL === 'undefined' || typeof URL.createObjectURL !== 'function') {
      return;
    }
    const json = `${JSON.stringify(backendOpenApi, null, 2)}\n`;
    const filename = buildOpenApiDownloadFilename(effectiveScope);
    const blob = new Blob([json], { type: 'application/json;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    try {
      const link = document.createElement('a');
      link.href = url;
      link.download = filename;
      link.click();
      toast.success(isZh ? `已下载 ${filename}` : `Downloaded ${filename}`);
    } finally {
      URL.revokeObjectURL(url);
    }
  }, [backendOpenApi, effectiveScope, isZh]);

  const toggleOperation = useCallback((opId: string) => {
    setExpandedOpIds((prev) => ({ ...prev, [opId]: !prev[opId] }));
  }, []);

  const hasActiveFilter = searchQuery.trim().length > 0 || methodFilter !== 'ALL' || tagFilter !== 'ALL';

  if (subView !== 'guide' && loading && !data && !error) {
    return (
      <div data-testid="api-reference-panel" className={cn('min-w-0', className)}>
        <ApiReferenceSkeleton />
      </div>
    );
  }

  return (
    <div data-testid="api-reference-panel" className={cn('min-w-0 space-y-5', className)}>
      {/* Header Metrics & Quick Actions */}
      <Card className="min-w-0 overflow-hidden border-border bg-card">
        <CardContent className="p-4 sm:p-5">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="min-w-0 flex-1 space-y-2">
              <div className="flex items-center gap-2">
                <span className="inline-flex size-7 shrink-0 items-center justify-center rounded-lg border border-border/70 bg-muted/55 text-foreground/80">
                  <BookOpen className="size-3.5" aria-hidden="true" />
                </span>
                <h2 className="truncate text-base font-semibold tracking-tight text-foreground">
                  {isZh ? '开发文档' : 'Developer Docs'}
                </h2>
              </div>
              <p className="text-xs leading-relaxed text-muted-foreground">
                {effectiveScope === 'platform'
                  ? isZh
                    ? '平台全量 OpenAPI 3.1.0 参考、同源 BFF 路由与 SSE 协议、服务端规范签名接入、4-SPA 分源部署与企业级定制开发指南。'
                    : 'Full platform OpenAPI 3.1.0 reference, same-origin BFF routes & SSE protocol, server-side request signing, 4-SPA split-origin deployment, and enterprise customization guide.'
                  : isZh
                    ? '租户级 OpenAPI 3.1.0 参考、同源 BFF 与 SSE 协议、工作区前端定制、受治理模块/外部技能扩展与多语言开发指南。'
                    : 'Tenant-scoped OpenAPI 3.1.0 reference, same-origin BFF & SSE protocol, Workspace UI customization, governed module/external skill extensions, and multi-language development guide.'}
              </p>

              {/* Monochrome Metrics Bar */}
              <div className="flex flex-wrap items-center gap-2 pt-1">
                <Badge
                  variant="outline"
                  className="border-border bg-muted/40 font-mono text-[11px] font-medium text-foreground tabular-nums"
                >
                  OpenAPI {openApiVersion}
                </Badge>
                <Badge
                  data-testid="api-ref-scope-badge"
                  variant="outline"
                  className="border-foreground/20 bg-foreground/[0.06] text-[11px] font-medium text-foreground"
                >
                  {effectiveScope === 'platform'
                    ? isZh
                      ? '平台全量视角'
                      : 'Platform Full Scope'
                    : isZh
                      ? '租户视角'
                      : 'Tenant Scope'}
                </Badge>
                <Badge
                  variant="outline"
                  className="border-border bg-background font-mono text-[11px] text-muted-foreground tabular-nums"
                >
                  {operations.length} {isZh ? '个端点' : 'endpoints'}
                </Badge>
                <Badge
                  variant="outline"
                  className="border-border bg-background font-mono text-[11px] text-muted-foreground tabular-nums"
                >
                  {schemaNames.length} {isZh ? '个模型' : 'schemas'}
                </Badge>
                {scope === 'platform' && effectiveScope === 'tenant' && (
                  <span className="text-[11px] text-muted-foreground">
                    {isZh
                      ? '（当前 BFF 仅暴露租户范围契约）'
                      : '(Scoped to tenant view by BFF policy)'}
                  </span>
                )}
              </div>
            </div>

            {/* Quick Action Buttons */}
            <div className="flex flex-wrap items-center gap-2">
              <Button
                type="button"
                variant="outline"
                size="xs"
                disabled={!backendOpenApi}
                onClick={handleDownloadOpenApi}
                className="h-7 gap-1.5 text-xs transition-colors"
              >
                <Download className="size-3.5 shrink-0" aria-hidden="true" />
                <span>{isZh ? '下载 OpenAPI JSON' : 'Download OpenAPI JSON'}</span>
              </Button>
              <Button
                type="button"
                variant="outline"
                size="xs"
                onClick={() =>
                  void handleCopy('cli-export', OPENAPI_CLI_EXPORT_CMD, ' CLI 导出命令', 'CLI export command')
                }
                className="h-7 gap-1.5 text-xs transition-colors"
              >
                {copiedKey === 'cli-export' ? (
                  <Check className="size-3.5 shrink-0" aria-hidden="true" />
                ) : (
                  <Terminal className="size-3.5 shrink-0" aria-hidden="true" />
                )}
                <span>{isZh ? '复制 CLI 导出命令' : 'Copy CLI Export'}</span>
              </Button>
              <Button
                type="button"
                variant="outline"
                size="xs"
                disabled={loading}
                onClick={() => void loadCatalog()}
                className="h-7 gap-1.5 text-xs transition-colors"
              >
                <RefreshCw
                  className={cn('size-3.5 shrink-0', loading && 'animate-spin')}
                  aria-hidden="true"
                />
                <span>{isZh ? '刷新' : 'Refresh'}</span>
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Graceful Error Banner */}
      {error && subView !== 'guide' && (
        <Alert variant="destructive" data-testid="api-ref-error-banner">
          <AlertCircle className="size-4" aria-hidden="true" />
          <AlertTitle>{isZh ? 'API 参考加载失败' : 'Failed to load API reference'}</AlertTitle>
          <AlertDescription className="mt-1 flex flex-wrap items-center justify-between gap-2">
            <span className="min-w-0 break-all font-mono text-[11px]">{error}</span>
            <Button
              type="button"
              variant="outline"
              size="xs"
              disabled={loading}
              onClick={() => void loadCatalog()}
              className="h-7 shrink-0 gap-1.5 border-destructive/30 text-xs text-destructive hover:bg-destructive/10 transition-colors"
            >
              <RefreshCw className="size-3 shrink-0" aria-hidden="true" />
              <span>{isZh ? '重试' : 'Retry'}</span>
            </Button>
          </AlertDescription>
        </Alert>
      )}

      {/* 3 Clean Sub-View Segmented Tabs */}
      <div
        role="tablist"
        aria-label={isZh ? '开发文档视图切换' : 'Developer Docs Views'}
        className="inline-flex max-w-full flex-wrap items-center gap-1 rounded-lg border border-border/70 bg-muted/40 p-1"
      >
        {(
          [
            {
              id: 'guide' as const,
              icon: Code2,
              label: isZh ? '定制开发指南' : 'Customization Guide',
              count: GUIDE_CHAPTER_ORDER.length,
            },
            {
              id: 'backend' as const,
              icon: Server,
              label: isZh ? '后端 OpenAPI 参考' : 'Backend OpenAPI Reference',
              count: operations.length,
            },
            {
              id: 'bff' as const,
              icon: Radio,
              label: isZh ? 'BFF 路由与 SSE 协议' : 'BFF Routes & SSE Protocol',
              count: bffRoutes.length,
            },
          ] as const
        ).map((tabItem) => {
          const active = subView === tabItem.id;
          const Icon = tabItem.icon;
          return (
            <button
              key={tabItem.id}
              type="button"
              role="tab"
              aria-selected={active}
              data-testid={`api-ref-tab-${tabItem.id}`}
              onClick={() => selectSubView(tabItem.id)}
              className={cn(
                'inline-flex cursor-pointer items-center gap-1.5 rounded-md border px-3 py-1.5 text-xs font-medium whitespace-nowrap transition-colors outline-none focus-visible:ring-2 focus-visible:ring-ring/50',
                active
                  ? 'border-border/70 bg-background text-foreground shadow-xs'
                  : 'border-transparent text-muted-foreground hover:text-foreground',
              )}
            >
              <Icon className="size-3.5 shrink-0" aria-hidden="true" />
              <span>{tabItem.label}</span>
              <span className="ml-0.5 rounded bg-muted/70 px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground tabular-nums">
                {tabItem.count}
              </span>
            </button>
          );
        })}
      </div>

      {/* Sub-View 1: Backend Runtime API (OpenAPI 3.1.0) */}
      {subView === 'backend' && (
        <div role="tabpanel" data-testid="api-ref-panel-backend" className="min-w-0 space-y-4">
          {/* Search + Method Filter + Scrollable Tag Chips */}
          <Card className="min-w-0 overflow-hidden border-border bg-card">
            <CardContent className="space-y-3 p-4">
              <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
                <div className="relative min-w-0 flex-1">
                  <Search
                    className="pointer-events-none absolute top-1/2 left-2.5 size-3.5 -translate-y-1/2 text-muted-foreground"
                    aria-hidden="true"
                  />
                  <Input
                    type="text"
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    placeholder={
                      isZh
                        ? '按路径、摘要、标签或方法筛选端点…'
                        : 'Filter endpoints by path, summary, tag, or method...'
                    }
                    aria-label={isZh ? '搜索端点' : 'Search endpoints'}
                    className="h-8 pl-8 pr-8 text-xs"
                  />
                  {searchQuery && (
                    <button
                      type="button"
                      onClick={() => setSearchQuery('')}
                      aria-label={isZh ? '清空搜索' : 'Clear search'}
                      className="absolute top-1/2 right-2 -translate-y-1/2 cursor-pointer rounded p-0.5 text-muted-foreground hover:text-foreground transition-colors"
                    >
                      <X className="size-3.5" aria-hidden="true" />
                    </button>
                  )}
                </div>

                {/* HTTP Method Segmented Filter */}
                <div className="inline-flex shrink-0 flex-wrap items-center gap-1 rounded-md border border-border/70 bg-muted/40 p-0.5">
                  {METHOD_FILTER_OPTIONS.map((m) => {
                    const active = methodFilter === m;
                    return (
                      <button
                        key={m}
                        type="button"
                        onClick={() => setMethodFilter(m)}
                        className={cn(
                          'cursor-pointer rounded px-2.5 py-1 font-mono text-[11px] font-medium transition-colors',
                          active
                            ? 'bg-foreground text-background'
                            : 'text-muted-foreground hover:text-foreground',
                        )}
                      >
                        {m}
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Scrollable Tag Filter Chips */}
              {tagCounts.length > 0 && (
                <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
                  <button
                    type="button"
                    onClick={() => setTagFilter('ALL')}
                    className={cn(
                      'inline-flex shrink-0 cursor-pointer items-center gap-1 rounded-md border px-2 py-1 text-[11px] font-medium whitespace-nowrap transition-colors',
                      tagFilter === 'ALL'
                        ? 'border-foreground/30 bg-foreground text-background'
                        : 'border-border bg-background text-muted-foreground hover:text-foreground',
                    )}
                  >
                    <span>{isZh ? '全部标签' : 'All tags'}</span>
                    <span className="font-mono text-[10px] opacity-80 tabular-nums">{operations.length}</span>
                  </button>
                  {tagCounts.map(([tag, count]) => {
                    const active = tagFilter === tag;
                    return (
                      <button
                        key={tag}
                        type="button"
                        onClick={() => setTagFilter(tag)}
                        className={cn(
                          'inline-flex shrink-0 cursor-pointer items-center gap-1 rounded-md border px-2 py-1 font-mono text-[11px] whitespace-nowrap transition-colors',
                          active
                            ? 'border-foreground/30 bg-foreground text-background'
                            : 'border-border bg-background text-muted-foreground hover:text-foreground',
                        )}
                      >
                        <span>{tag}</span>
                        <span className="text-[10px] opacity-75 tabular-nums">{count}</span>
                      </button>
                    );
                  })}
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-muted-foreground">
                <span className="tabular-nums">
                  {isZh
                    ? `显示 ${filteredOperations.length} / ${operations.length} 个端点`
                    : `Showing ${filteredOperations.length} of ${operations.length} endpoints`}
                </span>
                {hasActiveFilter && (
                  <button
                    type="button"
                    onClick={() => {
                      setSearchQuery('');
                      setMethodFilter('ALL');
                      setTagFilter('ALL');
                    }}
                    className="cursor-pointer font-medium text-foreground underline-offset-4 hover:underline"
                  >
                    {isZh ? '重置筛选' : 'Reset filters'}
                  </button>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Expandable Endpoint Accordion List */}
          {filteredOperations.length === 0 ? (
            <div className="rounded-xl border border-dashed border-border bg-card p-8 text-center text-xs text-muted-foreground">
              {operations.length === 0
                ? isZh
                  ? '暂无可展示的 OpenAPI 端点。'
                  : 'No OpenAPI endpoints available.'
                : isZh
                  ? '没有匹配当前筛选条件的端点。'
                  : 'No endpoints match the current filters.'}
            </div>
          ) : (
            <div className="min-w-0 divide-y divide-border/70 overflow-hidden rounded-xl border border-border bg-card">
              {filteredOperations.map((op) => {
                const expanded = Boolean(expandedOpIds[op.id]);
                const activeSnippetTab = snippetTabByOp[op.id] ?? 'curl';
                const requestBodyPrimary = extractPrimaryRequestBodySchema(op.requestBody);
                const resolvedBodySchema = requestBodyPrimary?.schema
                  ? resolveSchemaNode(requestBodyPrimary.schema, rootSchemas, 0, new Set())
                  : null;
                const responseEntries = Object.entries(op.responses).sort(([a], [b]) => a.localeCompare(b));
                const securitySchemes = Array.from(
                  new Set(op.security.flatMap((entry) => Object.keys(entry))),
                );
                const snippetText =
                  activeSnippetTab === 'curl'
                    ? buildEndpointCurlSnippet(op, effectiveScope, { tenantId, principalId, rootSchemas })
                    : buildBffFetchSnippet(op, effectiveScope, { tenantId, principalId, rootSchemas });
                const snippetCopyKey = `${op.id}:${activeSnippetTab}`;

                return (
                  <div key={op.id} className="min-w-0">
                    <button
                      type="button"
                      aria-expanded={expanded}
                      onClick={() => toggleOperation(op.id)}
                      className="flex w-full min-w-0 cursor-pointer items-center gap-3 px-4 py-3 text-left transition-colors hover:bg-muted/40"
                    >
                      <span
                        className={cn(
                          'inline-flex w-14 shrink-0 items-center justify-center rounded border px-1.5 py-0.5 text-center font-mono text-[11px] font-semibold uppercase tracking-tight',
                          getMethodBadgeClass(op.method),
                        )}
                      >
                        {op.method}
                      </span>
                      <code className="min-w-0 flex-1 truncate font-mono text-xs text-foreground">
                        {renderFormattedPath(op.path)}
                      </code>
                      {op.summary && (
                        <span className="hidden max-w-[36%] truncate text-xs text-muted-foreground md:inline">
                          {op.summary}
                        </span>
                      )}
                      {op.streaming && (
                        <span className="hidden shrink-0 rounded border border-border bg-muted/50 px-1.5 py-0.5 font-mono text-[10px] text-foreground/80 sm:inline-flex">
                          SSE
                        </span>
                      )}
                      <span className="hidden shrink-0 rounded border border-border/70 bg-muted/35 px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground lg:inline-flex">
                        {op.tags[0]}
                      </span>
                      {expanded ? (
                        <ChevronDown className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                      ) : (
                        <ChevronRight className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                      )}
                    </button>

                    {expanded && (
                      <div className="min-w-0 space-y-4 border-t border-border/60 bg-muted/20 px-4 py-4">
                        {/* Summary, Description & Security */}
                        <div className="space-y-2">
                          {op.summary && (
                            <div className="text-xs font-medium text-foreground">{op.summary}</div>
                          )}
                          {op.description && (
                            <p className="text-xs leading-relaxed text-muted-foreground">{op.description}</p>
                          )}
                          <div className="flex flex-wrap items-center gap-1.5">
                            {op.tags.map((tag) => (
                              <Badge
                                key={tag}
                                variant="outline"
                                className="border-border bg-background font-mono text-[10px] text-muted-foreground"
                              >
                                {tag}
                              </Badge>
                            ))}
                            {securitySchemes.length > 0 && (
                              <Badge
                                variant="outline"
                                className="border-border bg-muted/40 font-mono text-[10px] text-foreground/80"
                              >
                                <Lock className="size-2.5" aria-hidden="true" />
                                {securitySchemes.join(' | ')}
                              </Badge>
                            )}
                            {op.deprecated && (
                              <Badge
                                variant="outline"
                                className="border-destructive/30 bg-destructive/8 font-mono text-[10px] text-destructive"
                              >
                                deprecated
                              </Badge>
                            )}
                          </div>
                        </div>

                        {/* Parameters Table */}
                        {op.parameters.length > 0 && (
                          <div className="min-w-0 space-y-1.5">
                            <div className="flex items-center justify-between">
                              <h4 className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                                {isZh ? '请求参数' : 'Parameters'}
                              </h4>
                              <span className="font-mono text-[10px] text-muted-foreground tabular-nums">
                                {op.parameters.length}
                              </span>
                            </div>
                            <div className="overflow-hidden rounded-lg border border-border bg-background">
                              <Table>
                                <TableHeader>
                                  <TableRow>
                                    <TableHead className="w-[26%]">{isZh ? '参数名' : 'Name'}</TableHead>
                                    <TableHead className="w-[14%]">{isZh ? '位置' : 'In'}</TableHead>
                                    <TableHead className="w-[16%]">{isZh ? '类型' : 'Type'}</TableHead>
                                    <TableHead className="w-[12%]">{isZh ? '必需' : 'Required'}</TableHead>
                                    <TableHead>{isZh ? '说明' : 'Description'}</TableHead>
                                  </TableRow>
                                </TableHeader>
                                <TableBody>
                                  {op.parameters.map((param) => {
                                    const paramTypeNode = param.schema
                                      ? resolveSchemaNode(param.schema, rootSchemas, 0, new Set())
                                      : null;
                                    return (
                                      <TableRow key={`${param.in}:${param.name}`}>
                                        <TableCell className="py-2 font-mono text-xs text-foreground">
                                          {param.name}
                                        </TableCell>
                                        <TableCell className="py-2">
                                          <span className="rounded border border-border bg-muted/40 px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                                            {param.in}
                                          </span>
                                        </TableCell>
                                        <TableCell className="py-2 font-mono text-[11px] text-muted-foreground">
                                          {paramTypeNode ? paramTypeNode.type : 'string'}
                                        </TableCell>
                                        <TableCell className="py-2 text-[11px] text-muted-foreground">
                                          {param.required
                                            ? isZh
                                              ? '必需'
                                              : 'Yes'
                                            : isZh
                                              ? '可选'
                                              : 'No'}
                                        </TableCell>
                                        <TableCell className="py-2 text-xs text-muted-foreground">
                                          {param.description || '—'}
                                        </TableCell>
                                      </TableRow>
                                    );
                                  })}
                                </TableBody>
                              </Table>
                            </div>
                          </div>
                        )}

                        {/* Request Body Schema Tree */}
                        {resolvedBodySchema && (
                          <div className="min-w-0 space-y-1.5">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <h4 className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                                {isZh ? '请求体结构' : 'Request Body Schema'}
                              </h4>
                              <div className="flex items-center gap-1.5">
                                {requestBodyPrimary?.contentType && (
                                  <span className="rounded border border-border bg-background px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                                    {requestBodyPrimary.contentType}
                                  </span>
                                )}
                                {op.requestBody?.required && (
                                  <span className="rounded border border-foreground/20 bg-foreground/[0.06] px-1.5 py-0.5 font-mono text-[10px] text-foreground">
                                    {isZh ? '必需' : 'required'}
                                  </span>
                                )}
                              </div>
                            </div>
                            <div className="min-w-0 overflow-x-auto rounded-lg border border-border bg-background p-3">
                              <SchemaTreeView node={resolvedBodySchema} locale={locale} />
                            </div>
                          </div>
                        )}

                        {/* Responses */}
                        {responseEntries.length > 0 && (
                          <div className="min-w-0 space-y-1.5">
                            <h4 className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                              {isZh ? '响应状态码' : 'Responses'}
                            </h4>
                            <div className="divide-y divide-border/60 rounded-lg border border-border bg-background">
                              {responseEntries.map(([statusCode, respObj]) => (
                                <div key={statusCode} className="flex items-start gap-3 px-3 py-2 text-xs">
                                  <span
                                    className={cn(
                                      'inline-flex w-12 shrink-0 items-center justify-center rounded border px-1.5 py-0.5 text-center font-mono text-[11px] font-medium tabular-nums',
                                      getStatusBadgeClass(statusCode),
                                    )}
                                  >
                                    {statusCode}
                                  </span>
                                  <span className="min-w-0 flex-1 text-muted-foreground">
                                    {respObj.description || '—'}
                                  </span>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Copyable Code Snippets (Backend cURL vs BFF Fetch) */}
                        <div className="min-w-0 space-y-1.5">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="inline-flex items-center gap-1 rounded-md border border-border/70 bg-background p-0.5">
                              <button
                                type="button"
                                onClick={() =>
                                  setSnippetTabByOp((prev) => ({ ...prev, [op.id]: 'curl' }))
                                }
                                className={cn(
                                  'cursor-pointer rounded px-2 py-1 font-mono text-[11px] transition-colors',
                                  activeSnippetTab === 'curl'
                                    ? 'bg-foreground text-background'
                                    : 'text-muted-foreground hover:text-foreground',
                                )}
                              >
                                {isZh ? '后端 cURL（服务端签名）' : 'Backend cURL (Signed)'}
                              </button>
                              <button
                                type="button"
                                onClick={() =>
                                  setSnippetTabByOp((prev) => ({ ...prev, [op.id]: 'bff' }))
                                }
                                className={cn(
                                  'cursor-pointer rounded px-2 py-1 font-mono text-[11px] transition-colors',
                                  activeSnippetTab === 'bff'
                                    ? 'bg-foreground text-background'
                                    : 'text-muted-foreground hover:text-foreground',
                                )}
                              >
                                {isZh ? '同源 BFF Fetch' : 'BFF Fetch (/api/*)'}
                              </button>
                            </div>
                            <Button
                              type="button"
                              variant="outline"
                              size="xs"
                              onClick={() =>
                                void handleCopy(
                                  snippetCopyKey,
                                  snippetText,
                                  activeSnippetTab === 'curl' ? ' cURL 示例' : ' BFF Fetch 示例',
                                  activeSnippetTab === 'curl' ? 'cURL snippet' : 'BFF fetch snippet',
                                )
                              }
                              className="h-7 gap-1.5 text-xs transition-colors"
                            >
                              {copiedKey === snippetCopyKey ? (
                                <Check className="size-3 shrink-0" aria-hidden="true" />
                              ) : (
                                <Copy className="size-3 shrink-0" aria-hidden="true" />
                              )}
                              <span>{isZh ? '复制示例' : 'Copy'}</span>
                            </Button>
                          </div>
                          <pre className="min-w-0 overflow-x-auto rounded-lg border border-border bg-background px-3.5 py-3 font-mono text-xs leading-relaxed text-foreground">
                            <code>{snippetText}</code>
                          </pre>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {/* Collapsible Component Schemas Directory */}
          {schemaNames.length > 0 && (
            <Card className="min-w-0 overflow-hidden border-border bg-card">
              <button
                type="button"
                aria-expanded={schemasExpanded}
                onClick={() => setSchemasExpanded((prev) => !prev)}
                className="flex w-full cursor-pointer items-center justify-between gap-3 px-5 py-3.5 text-left transition-colors hover:bg-muted/40"
              >
                <div className="flex min-w-0 items-center gap-2">
                  <Boxes className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                  <span className="text-xs font-semibold text-foreground">
                    {isZh ? '数据模型字典（components.schemas）' : 'Component Schemas (components.schemas)'}
                  </span>
                  <span className="rounded border border-border bg-muted/40 px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground tabular-nums">
                    {schemaNames.length}
                  </span>
                </div>
                {schemasExpanded ? (
                  <ChevronDown className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                ) : (
                  <ChevronRight className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                )}
              </button>
              {schemasExpanded && (
                <div className="divide-y divide-border/70 border-t border-border/70">
                  {schemaNames.map((schemaName) => {
                    const open = expandedSchemaName === schemaName;
                    return (
                      <div key={schemaName} className="min-w-0">
                        <button
                          type="button"
                          aria-expanded={open}
                          onClick={() => setExpandedSchemaName(open ? null : schemaName)}
                          className="flex w-full cursor-pointer items-center justify-between gap-2 px-5 py-2.5 text-left transition-colors hover:bg-muted/40"
                        >
                          <code className="truncate font-mono text-xs text-foreground">{schemaName}</code>
                          {open ? (
                            <ChevronDown className="size-3.5 shrink-0 text-muted-foreground" aria-hidden="true" />
                          ) : (
                            <ChevronRight className="size-3.5 shrink-0 text-muted-foreground" aria-hidden="true" />
                          )}
                        </button>
                        {open && (
                          <div className="overflow-x-auto border-t border-border/60 bg-muted/20 px-5 py-3">
                            <SchemaTreeView
                              node={resolveSchemaNode(
                                { $ref: `#/components/schemas/${schemaName}` },
                                rootSchemas,
                                0,
                                new Set(),
                              )}
                              locale={locale}
                            />
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </Card>
          )}
        </div>
      )}

      {/* Sub-View 2: BFF Routes & SSE Protocol */}
      {subView === 'bff' && (
        <div role="tabpanel" data-testid="api-ref-panel-bff" className="min-w-0 space-y-4">
          {/* Live BFF Edge Feature Flags */}
          <div className="flex flex-wrap items-center gap-2 rounded-xl border border-border bg-card px-4 py-3 text-xs">
            <span className="font-medium text-muted-foreground">
              {isZh ? '实时 BFF 边界门控：' : 'Live BFF Edge Gates:'}
            </span>
            <Badge
              variant="outline"
              className={cn(
                'font-mono text-[11px]',
                platformApiEnabled
                  ? 'border-foreground/25 bg-foreground/[0.06] text-foreground'
                  : 'border-border bg-muted/40 text-muted-foreground',
              )}
            >
              BFF_ENABLE_PLATFORM_API={platformApiEnabled ? '1' : '0'}
            </Badge>
            <Badge
              variant="outline"
              className={cn(
                'font-mono text-[11px]',
                connectorChannelEnabled
                  ? 'border-foreground/25 bg-foreground/[0.06] text-foreground'
                  : 'border-border bg-muted/40 text-muted-foreground',
              )}
            >
              BFF_ENABLE_CONNECTOR_CHANNEL={connectorChannelEnabled ? '1' : '0'}
            </Badge>
          </div>

          {/* Browser-Facing BFF Routes Table */}
          <Card className="min-w-0 overflow-hidden border-border bg-card">
            <CardHeader className="pb-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="min-w-0">
                  <CardTitle className="text-sm">
                    {isZh ? '浏览器侧 BFF 路由目录（/api/*）' : 'Browser-Facing BFF Routes (/api/*)'}
                  </CardTitle>
                  <CardDescription className="text-xs">
                    {isZh
                      ? '浏览器仅通过同源会话 Cookie 与 CSRF 令牌访问 BFF；后端签名密钥始终留在服务端。'
                      : 'Browsers authenticate exclusively via same-origin session cookies and CSRF tokens; backend signing keys never leave the BFF.'}
                  </CardDescription>
                </div>
                <Badge variant="outline" className="font-mono text-[11px] tabular-nums">
                  {bffRoutes.length} {isZh ? '条路由' : 'routes'}
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="pt-0">
              {bffRoutes.length === 0 ? (
                <div className="rounded-lg border border-dashed border-border p-6 text-center text-xs text-muted-foreground">
                  {isZh ? '暂无 BFF 路由元数据。' : 'No BFF route metadata available.'}
                </div>
              ) : (
                <div className="overflow-hidden rounded-lg border border-border">
                  <Table>
                    <TableHeader>
                      <TableRow>
                        <TableHead className="w-[15%]">{isZh ? '方法' : 'Methods'}</TableHead>
                        <TableHead className="w-[26%]">{isZh ? '路径与分组' : 'Path & Group'}</TableHead>
                        <TableHead className="w-[14%]">{isZh ? '鉴权层级' : 'Auth Tier'}</TableHead>
                        <TableHead className="w-[11%]">{isZh ? '状态' : 'Status'}</TableHead>
                        <TableHead>{isZh ? '上游映射与说明' : 'Upstream Mapping & Summary'}</TableHead>
                      </TableRow>
                    </TableHeader>
                    <TableBody>
                      {bffRoutes.map((route) => (
                        <TableRow key={`${route.group}:${route.path}`}>
                          <TableCell className="align-top py-2.5">
                            <div className="flex flex-wrap gap-1">
                              {(Array.isArray(route.methods) ? route.methods : []).map((method) => (
                                <span
                                  key={method}
                                  className={cn(
                                    'inline-flex w-14 shrink-0 items-center justify-center rounded border px-1.5 py-0.5 text-center font-mono text-[10px] font-semibold uppercase tracking-tight',
                                    getMethodBadgeClass(method),
                                  )}
                                >
                                  {method}
                                </span>
                              ))}
                            </div>
                          </TableCell>
                          <TableCell className="align-top py-2.5">
                            <div className="min-w-0 space-y-1">
                              <code className="block break-all font-mono text-xs text-foreground">
                                {route.path}
                              </code>
                              <span className="inline-block rounded border border-border/70 bg-muted/40 px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                                {route.group}
                              </span>
                            </div>
                          </TableCell>
                          <TableCell className="align-top py-2.5">
                            <Badge
                              variant="outline"
                              className="border-border bg-background font-mono text-[10px] text-muted-foreground"
                            >
                              {route.authTier}
                            </Badge>
                          </TableCell>
                          <TableCell className="align-top py-2.5">
                            <span
                              className={cn(
                                'inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-[11px] font-medium whitespace-nowrap',
                                route.enabled
                                  ? 'border-foreground/20 bg-foreground/[0.06] text-foreground'
                                  : 'border-border/70 bg-muted/40 text-muted-foreground',
                              )}
                            >
                              <span
                                className={cn(
                                  'size-1.5 rounded-full',
                                  route.enabled ? 'bg-foreground/80' : 'bg-muted-foreground/45',
                                )}
                                aria-hidden="true"
                              />
                              {route.enabled
                                ? isZh
                                  ? '已启用'
                                  : 'Enabled'
                                : isZh
                                  ? '已关闭'
                                  : 'Disabled'}
                            </span>
                          </TableCell>
                          <TableCell className="align-top py-2.5 text-xs">
                            <div className="min-w-0 space-y-1">
                              <p className="text-muted-foreground">
                                {pickLocalized(route.summary, locale) || '—'}
                              </p>
                              {route.upstreamMapping && (
                                <code className="block break-all rounded bg-muted/45 px-2 py-1 font-mono text-[11px] text-foreground/80">
                                  {route.upstreamMapping}
                                </code>
                              )}
                            </div>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Verified SSE Stream Event Catalog */}
          <Card className="min-w-0 overflow-hidden border-border bg-card">
            <CardHeader className="pb-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="min-w-0">
                  <CardTitle className="text-sm">
                    {isZh ? 'SSE 流式事件协议字典' : 'Verified SSE Stream Event Catalog'}
                  </CardTitle>
                  <CardDescription className="font-mono text-[11px]">
                    {'POST /api/stream/agent/sessions/{session_id}/turns/stream'}
                  </CardDescription>
                </div>
                <Badge variant="outline" className="font-mono text-[11px] tabular-nums">
                  {sseEvents.length} {isZh ? '种事件' : 'events'}
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="pt-0">
              {sseEvents.length === 0 ? (
                <div className="rounded-lg border border-dashed border-border p-6 text-center text-xs text-muted-foreground">
                  {isZh ? '暂无 SSE 事件目录。' : 'No SSE stream events available.'}
                </div>
              ) : (
                <div className="grid grid-cols-[minmax(0,1fr)] gap-2.5 md:grid-cols-[repeat(2,minmax(0,1fr))]">
                  {sseEvents.map((ev) => (
                    <div
                      key={ev.event}
                      className="flex min-w-0 flex-col gap-1.5 overflow-hidden rounded-lg border border-border bg-muted/25 p-3"
                    >
                      <div className="flex items-center gap-2">
                        <code className="rounded border border-border bg-background px-2 py-0.5 font-mono text-[11px] font-medium text-foreground">
                          {ev.event}
                        </code>
                      </div>
                      <p className="text-xs leading-relaxed text-muted-foreground">
                        {pickLocalized(ev.summary, locale) || '—'}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}

      {/* Sub-View 3: Substantive 4-Chapter Customization Guide */}
      {subView === 'guide' && (() => {
        const chapterMeta: ReadonlyArray<{
          id: GuideChapterId;
          num: string;
          icon: React.ComponentType<{ className?: string }>;
          label: LocalizedCopy;
          summary: LocalizedCopy;
        }> = [
          {
            id: 'workspace',
            num: '01',
            icon: FileCode2,
            label: { 'zh-CN': '工作区前端定制', en: 'Workspace Customization' },
            summary: {
              'zh-CN': '扩展所有权边界、defineStudioExtension 完整模板、四层多语言体系与平台底座原语',
              en: 'Extension ownership boundaries, defineStudioExtension template, 4-tier i18n, and platform primitives',
            },
          },
          {
            id: 'sdk',
            num: '02',
            icon: Layers,
            label: { 'zh-CN': '独立应用与 TS SDK', en: 'Standalone App & TS SDK' },
            summary: {
              'zh-CN': '基于 minimal-app 构建自定义工作区 SPA，免改造复用 /tenant 与 /admin 管理面与纯 TS SDK',
              en: 'Build a bespoke Vite 8 + React 19 app from minimal-app while keeping /tenant & /admin turnkey',
            },
          },
          {
            id: 'backend-ext',
            num: '03',
            icon: Boxes,
            label: { 'zh-CN': '后端模块、技能与 MCP', en: 'Backend Modules & Skills' },
            summary: {
              'zh-CN': '受治理模块目录与 manifest.json、外部声明式技能与摘要钉扎、外部 MCP 与离线 OpenAPI 导出',
              en: 'Extra governed modules, external declarative skills with digest pinning, MCP registration & OpenAPI CLI',
            },
          },
          {
            id: 'protocol-deploy',
            num: '04',
            icon: Globe,
            label: { 'zh-CN': '协议直连与 4-SPA 部署', en: 'Protocol & 4-SPA Deploy' },
            summary: {
              'zh-CN': 'OpenAI SDK 直连、服务端规范签名、4-SPA 同源/分源部署拓扑与仓库文档索引',
              en: 'Headless OpenAI SDK, canonical server-side signing, co-hosted vs split-origin 4-SPA topology & docs map',
            },
          },
        ];

        const showChapter = (id: GuideChapterId) => guideChapter === 'all' || guideChapter === id;
        const activeIdx =
          guideChapter === 'all' ? -1 : GUIDE_CHAPTER_ORDER.indexOf(guideChapter);
        const prevChapter = activeIdx > 0 ? chapterMeta[activeIdx - 1] : null;
        const nextChapter =
          activeIdx >= 0 && activeIdx < chapterMeta.length - 1 ? chapterMeta[activeIdx + 1] : null;

        return (
          <div role="tabpanel" data-testid="api-ref-panel-guide" className="min-w-0 space-y-5">
            {/* Monochrome Interactive Chapter Pill Nav */}
            <Card className="min-w-0 overflow-hidden border-border bg-card">
              <CardContent className="space-y-3 p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="text-xs font-semibold text-foreground">
                      {isZh ? '端到端定制开发指南（4 章）' : 'End-to-End Customization Guide (4 Chapters)'}
                    </div>
                    <p className="mt-0.5 text-[11px] text-muted-foreground">
                      {isZh
                        ? '覆盖工作区扩展区、四层多语言契约、纯 TS SDK、独立应用模板、后端模块/外部技能及协议直连部署。'
                        : 'Covers Workspace extension zones, 4-tier localization, pure TS SDK, standalone app template, backend extensions, and headless deployment.'}
                    </p>
                  </div>
                  <button
                    type="button"
                    data-testid="guide-chapter-all"
                    onClick={() => selectGuideChapter(guideChapter === 'all' ? 'workspace' : 'all')}
                    className={cn(
                      'inline-flex shrink-0 cursor-pointer items-center gap-1.5 rounded-md border px-2.5 py-1 text-[11px] font-medium whitespace-nowrap transition-colors',
                      guideChapter === 'all'
                        ? 'border-foreground/30 bg-foreground text-background'
                        : 'border-border bg-background text-muted-foreground hover:text-foreground',
                    )}
                  >
                    {guideChapter === 'all'
                      ? isZh
                        ? '按章节浏览'
                        : 'Single Chapter View'
                      : isZh
                        ? '展开全部 4 章'
                        : 'Expand All 4 Chapters'}
                  </button>
                </div>

                <div
                  role="tablist"
                  aria-label={isZh ? '定制开发指南章节' : 'Customization Guide Chapters'}
                  className="grid grid-cols-[minmax(0,1fr)] gap-2 sm:grid-cols-[repeat(2,minmax(0,1fr))] lg:grid-cols-[repeat(4,minmax(0,1fr))]"
                >
                  {chapterMeta.map((ch) => {
                    const active = guideChapter === ch.id;
                    const Icon = ch.icon;
                    return (
                      <button
                        key={ch.id}
                        type="button"
                        role="tab"
                        aria-selected={active}
                        data-testid={`guide-chapter-pill-${ch.id}`}
                        onClick={() => selectGuideChapter(ch.id)}
                        className={cn(
                          'flex min-w-0 cursor-pointer flex-col gap-1 rounded-lg border px-3 py-2.5 text-left transition-colors outline-none focus-visible:ring-2 focus-visible:ring-ring/50',
                          active
                            ? 'border-foreground/35 bg-foreground text-background'
                            : 'border-border bg-background text-foreground hover:bg-muted/40',
                        )}
                      >
                        <div className="flex min-w-0 items-center gap-1.5">
                          <span
                            className={cn(
                              'shrink-0 font-mono text-[10px] font-semibold tabular-nums',
                              active ? 'text-background/75' : 'text-muted-foreground',
                            )}
                          >
                            {ch.num}
                          </span>
                          <Icon
                            className={cn(
                              'size-3.5 shrink-0',
                              active ? 'text-background/90' : 'text-muted-foreground',
                            )}
                            aria-hidden="true"
                          />
                          <span className="truncate text-xs font-medium">{pickLocalized(ch.label, locale)}</span>
                        </div>
                        <p
                          className={cn(
                            'line-clamp-2 text-[11px] leading-snug',
                            active ? 'text-background/80' : 'text-muted-foreground',
                          )}
                        >
                          {pickLocalized(ch.summary, locale)}
                        </p>
                      </button>
                    );
                  })}
                </div>
              </CardContent>
            </Card>

            {/* CHAPTER 1: Workspace Customization & Extensions */}
            {showChapter('workspace') && (
              <section data-testid="guide-section-workspace" className="min-w-0 space-y-4">
                <Card className="min-w-0 overflow-hidden border-border bg-card">
                  <CardHeader className="pb-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="outline" className="font-mono text-[10px] tabular-nums">
                        01
                      </Badge>
                      <CardTitle className="text-sm">
                        {isZh
                          ? '工作区前端定制与升级安全所有权边界'
                          : 'Workspace Customization & Upgrade-Safe Ownership Boundaries'}
                      </CardTitle>
                    </div>
                    <CardDescription className="text-xs leading-relaxed">
                      {isZh
                        ? '所有垂直业务插件、自定义技能、侧边画布、全屏页面与品牌覆盖统一收敛在扩展区，避免修改上游核心文件，保障后续零冲突合并上游更新。'
                        : 'Keep custom business plugins, skills, inspector panels, fullscreen pages, and branding strictly inside the downstream extension zone so upstream merges stay conflict-free.'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4 pt-0">
                    {/* File Ownership Table */}
                    <div className="overflow-hidden rounded-lg border border-border">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead className="w-[34%]">{isZh ? '仓库路径' : 'Repository Path'}</TableHead>
                            <TableHead className="w-[18%]">{isZh ? '所有者' : 'Owner'}</TableHead>
                            <TableHead>{isZh ? '职责与升级规则' : 'Purpose & Upgrade Contract'}</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {[
                            {
                              path: 'apps/web/extensions/index.ts',
                              owner: isZh ? '下游业务方' : 'Downstream',
                              rule: isZh
                                ? '唯一前端扩展注册入口（defineStudioExtension）；上游 CI 强制检查为空桩，用于注册品牌、插件、技能、/ext/<slug> 页面、主题变量与 i18nOverrides。'
                                : 'Single frontend extension entry (defineStudioExtension); upstream CI asserts an empty stub. Registers branding, plugins, skills, /ext/<slug> pages, themeTokens, and i18nOverrides.',
                            },
                            {
                              path: 'apps/web/extensions/policy.ts',
                              owner: isZh ? '下游业务方' : 'Downstream',
                              rule: isZh
                                ? '服务端安全增量 HITL 工具名单（EXTENSION_HITL_APPROVAL_TOOLS）；零 React/DOM 依赖，由 BFF 与 UI 共同加载，严格叠加于上游默认策略之上。'
                                : 'Server-safe additive HITL tool allowlist (EXTENSION_HITL_APPROVAL_TOOLS); zero React/DOM imports, shared by BFF routes and UI, strictly additive over upstream defaults.',
                            },
                            {
                              path: 'apps/web/extensions/**',
                              owner: isZh ? '下游业务方' : 'Downstream',
                              rule: isZh
                                ? '存放全部私有业务组件、产物渲染器、工作区画布面板与 /ext/<slug> 扩展页面源码。'
                                : 'Home for all custom business components, artifact/tool renderers, inspector panels, and custom /ext/<slug> pages.',
                            },
                            {
                              path: 'apps/web/plugins/packs/',
                              owner: isZh ? '官方可选包' : 'Official Packs',
                              rule: isZh
                                ? '按需构建期白名单启用（VITE_VERONICA_PLUGIN_PACKS），上游默认关闭，遇到未知包名 fail-closed 拒绝；运行期仍受租户/应用授权与 RBAC 约束。'
                                : 'Build-time opt-in allowlist (VITE_VERONICA_PLUGIN_PACKS), default-off upstream, fail-closed on unknown IDs; runtime visibility still gated by tenant/app entitlements and RBAC.',
                            },
                            {
                              path: 'apps/web/{spa,components,lib,sdk,server}/, studio.config.ts, studio.policy.ts',
                              owner: isZh ? '上游只读核心' : 'Upstream Read-Only',
                              rule: isZh
                                ? '严禁直接修改；通用平台底座缺口应通过领域无关契约沉淀至上游核心，确保 git merge upstream/main 平滑升级。'
                                : 'Do not edit directly in downstream forks; upstream generic capabilities via domain-neutral contracts to preserve clean upstream merges.',
                            },
                          ].map((row) => (
                            <TableRow key={row.path}>
                              <TableCell className="align-top py-2.5">
                                <code className="block break-all font-mono text-[11px] text-foreground">
                                  {row.path}
                                </code>
                              </TableCell>
                              <TableCell className="align-top py-2.5">
                                <Badge
                                  variant="outline"
                                  className="border-border bg-muted/40 text-[10px] font-medium text-foreground"
                                >
                                  {row.owner}
                                </Badge>
                              </TableCell>
                              <TableCell className="align-top py-2.5 text-xs leading-relaxed text-muted-foreground">
                                {row.rule}
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>

                    {/* Complete Copyable defineStudioExtension + policy.ts Templates */}
                    <div className="space-y-3">
                      <div className="text-xs font-semibold text-foreground">
                        {isZh
                          ? '完整可复制模板：品牌、技能、StudioPluginHost 侧边画布、全屏 /ext/<slug> 与文案覆盖'
                          : 'Complete Copyable Template: Branding, Skill, StudioPluginHost Panel, Fullscreen /ext/<slug> & Overrides'}
                      </div>
                      <GuideCodeBlock
                        copyId="guide:ext-index"
                        title="apps/web/extensions/index.ts"
                        language="tsx"
                        code={GUIDE_SNIPPET_EXTENSION_INDEX}
                        copiedKey={copiedKey}
                        onCopy={handleCopy}
                        isZh={isZh}
                      />
                      <GuideCodeBlock
                        copyId="guide:ext-policy"
                        title="apps/web/extensions/policy.ts"
                        language="ts"
                        code={GUIDE_SNIPPET_EXTENSION_POLICY}
                        copiedKey={copiedKey}
                        onCopy={handleCopy}
                        isZh={isZh}
                      />
                    </div>
                  </CardContent>
                </Card>

                {/* 4-Tier Multi-Language Guide */}
                <Card className="min-w-0 overflow-hidden border-border bg-card">
                  <CardHeader className="pb-3">
                    <div className="flex items-center gap-2">
                      <Languages className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                      <CardTitle className="text-sm">
                        {isZh
                          ? '四层多语言体系（LocalizedText 与零国际化兼容）'
                          : '4-Tier Multi-Language System (LocalizedText & Zero-i18n Compatibility)'}
                      </CardTitle>
                    </div>
                    <CardDescription className="text-xs leading-relaxed">
                      {isZh
                        ? '平台目录与插件均支持四层确定性文案解析：企业可在不改第三方代码的前提下全局覆写任意标签；双语插件书写多语言映射；简单内部插件直接传纯字符串即可零配置工作。'
                        : 'Catalog entries and plugins resolve display labels deterministically across 4 tiers: enterprises can override any third-party label cleanly, bilingual plugins supply locale maps, and plain-string internal plugins work with zero i18n setup.'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4 pt-0">
                    <div className="overflow-hidden rounded-lg border border-border">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead className="w-[14%]">{isZh ? '优先级' : 'Tier'}</TableHead>
                            <TableHead className="w-[26%]">{isZh ? '来源与形式' : 'Source & Contract'}</TableHead>
                            <TableHead>{isZh ? '解析规则与适用场景' : 'Resolution Behavior & Use Case'}</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {[
                            {
                              tier: 'Tier 1',
                              source: 'i18nOverrides (catalog.<kind>.<id>.name)',
                              desc: isZh
                                ? '最高优先级。下游企业在 apps/web/extensions/index.ts 中按 catalog.<kind>.<id>.name（及 .description）覆盖内置或第三方插件/模块/技能/沙箱剖面文案，无需分叉上游代码。'
                                : 'Highest priority. Downstream enterprises override any built-in or third-party module, skill, sandbox profile, or extension via catalog.<kind>.<id>.name (and .description) in i18nOverrides without forking.',
                            },
                            {
                              tier: 'Tier 2',
                              source: "LocalizedText ({ 'zh-CN', en } | string)",
                              desc: isZh
                                ? '作者声明文案：多语言对象按「精确匹配 -> 语言主标签（如 zh-CN -> zh）-> default -> en -> 首个非空串」回退；纯字符串（如 name: "My Tool"）开箱即用，零国际化门槛。'
                                : 'Author-provided LocalizedText: locale maps resolve via exact match -> language subtag -> default -> en -> first non-empty string; plain strings (e.g. name: "My Tool") work out of the box with zero i18n boilerplate.',
                            },
                            {
                              tier: 'Tier 3',
                              source: 'Built-in Platform Catalog Dictionary',
                              desc: isZh
                                ? '内置领域无关词典：覆盖 10 项厂商中立沙箱能力剖面（自动归一化规范 URN）、内置受治理模块、内置技能包与核心扩展。'
                                : 'Domain-neutral built-in dictionary covering all 10 vendor-neutral sandbox capability profiles (auto-normalizing canonical URNs), built-in governed modules, built-in skill packages, and core extensions.',
                            },
                            {
                              tier: 'Tier 4',
                              source: 'Raw ID Fallback (Zero Duplicate Subtext)',
                              desc: isZh
                                ? '未提供任何文案时优雅回退至原始资源 ID，并在主标题等于 ID 时自动隐藏次级 ID 副标题，避免界面出现重复文本。'
                                : 'Gracefully falls back to raw resource ID and suppresses secondaryId whenever label matches id so unlocalized items never display duplicated text.',
                            },
                          ].map((row) => (
                            <TableRow key={row.tier}>
                              <TableCell className="align-top py-2.5 font-mono text-xs font-semibold tabular-nums text-foreground">
                                {row.tier}
                              </TableCell>
                              <TableCell className="align-top py-2.5">
                                <code className="block break-all font-mono text-[11px] text-foreground">
                                  {row.source}
                                </code>
                              </TableCell>
                              <TableCell className="align-top py-2.5 text-xs leading-relaxed text-muted-foreground">
                                {row.desc}
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>

                    <GuideCodeBlock
                      copyId="guide:localized-text"
                      title="LocalizedText & i18nOverrides"
                      language="ts"
                      code={GUIDE_SNIPPET_LOCALIZED_TEXT}
                      copiedKey={copiedKey}
                      onCopy={handleCopy}
                      isZh={isZh}
                    />
                  </CardContent>
                </Card>

                {/* StudioPluginHost & Platform Primitives Table */}
                <Card className="min-w-0 overflow-hidden border-border bg-card">
                  <CardHeader className="pb-3">
                    <div className="flex items-center gap-2">
                      <Shield className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                      <CardTitle className="text-sm">
                        {isZh
                          ? 'StudioPluginHost 与平台底座复用原语速查'
                          : 'StudioPluginHost & Platform Foundation Primitives Reference'}
                      </CardTitle>
                    </div>
                    <CardDescription className="text-xs leading-relaxed">
                      {isZh
                        ? '业务插件严禁重复实现流式解析、CoW 归约、安全预览框、本地二维码、交付对账或审批门禁；统一消费下方底座原语（完整台账见 docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md 与 tools/platform_foundation_registry.py）。'
                        : 'Never re-implement streaming parsers, CoW reducers, scriptless preview frames, offline QR, delivery reconciliation, or HITL gates inside business plugins. Reuse these platform primitives (full ledger in docs/PLATFORM_EXTENSION_FOUNDATION.md and tools/platform_foundation_registry.py).'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="pt-0">
                    <div className="overflow-hidden rounded-lg border border-border">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead className="w-[24%]">{isZh ? '底座能力域' : 'Primitive Area'}</TableHead>
                            <TableHead className="w-[34%]">{isZh ? '核心符号 / 路径' : 'Primary Symbols / Paths'}</TableHead>
                            <TableHead>{isZh ? '关键契约与安全不变量' : 'Key Contracts & Safety Invariants'}</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {[
                            {
                              area: isZh ? '插件宿主 SDK' : 'Scoped Plugin Host',
                              symbols: 'StudioPluginHost (host.view, host.actions, host.workspace)',
                              notes: isZh
                                ? '暴露只读会话视图（sessionId、activeBranchLeafId、streamMode、planSteps、deliveries、pendingDeliveries）与安全预填/导航；DTO 严格剥离 csrfToken、tenantId 与 approval_token，keepAlive 面板内置单调 scopeEpoch ABA 防串写围栏。'
                                : 'Read-only view (sessionId, activeBranchLeafId, streamMode, planSteps, deliveries, pendingDeliveries) plus safe prefill/navigation; strips csrfToken, tenantId, and approval_token, with monotonic scopeEpoch ABA fencing for keepAlive panels.',
                            },
                            {
                              area: isZh ? '结构化流与 CoW 归约' : 'Streaming Parser & CoW Reducer',
                              symbols: 'StructuredStreamParser, reduceStructuredDocumentSnapshots, inspectorArbitration.ts',
                              notes: isZh
                                ? '跨任意 SSE 分片边界确定性解析围栏 JSONL，区分代码围栏闭合与显式 commit 提交，保留上一个合法 committed 版本，并集中仲裁右侧画布焦点。'
                                : 'Chunk-boundary-safe fenced JSONL parser with six-exit prose projection, strict committed vs working CoW revision safety requiring explicit commit ops, and centralized inspector focus arbitration.',
                            },
                            {
                              area: isZh ? '无脚本安全预览与画布' : 'Scriptless Preview & Stage Kit',
                              symbols: 'verifyCompiledScriptlessHtml, CompilerOnlyScriptlessFrame, LiveCanvasShell, PresentationStageChrome',
                              notes: isZh
                                ? '面向确定性编译器产物的结构 + DOMParser 双重校验，在零能力 sandbox="" iframe + 严格 CSP 下渲染，并复用 16:9 演示舞台与快捷键。'
                                : 'Structural + browser DOMParser verification for deterministic compiler output mounted in a zero-capability sandbox="" iframe with strict CSP, plus reusable studio shell and 16:9 presentation stage.',
                            },
                            {
                              area: isZh ? '本地二维码与媒体交接' : 'Offline QR & Media Handoff',
                              symbols: 'encodeQrMatrix, renderQrSvgString, LocalQrHandoffModal, POST .../artifacts/bundle.zip',
                              notes: isZh
                                ? '零 CDN 纯 TS ISO/IEC 18004 矢量二维码编码，自动识别不可外连内网主机并提供 zip-slip 防护的多产物 ZIP 降级下载与受策略管控的 PNG/JPEG 公开交接（/p/<token>）。'
                                : 'Zero-CDN TypeScript ISO/IEC 18004 SVG QR encoder with local/private host detection, zip-slip-safe multi-artifact ZIP export, and policy-gated PNG/JPEG mobile handoff (/p/<token>).',
                            },
                            {
                              area: isZh ? '临时交付对账' : 'Delivery Reconciliation',
                              symbols: 'liveDeliveries.ts, artifacts.ts (artifact_published SSE)',
                              notes: isZh
                                ? '回合中临时交付状态机（published_pending -> awaiting_catalog -> confirmed/unavailable）自动与后端活跃分支权威交付目录对账。'
                                : 'Mid-turn provisional pending-delivery state machine reconciled deterministically against authoritative active-branch server deliveries.',
                            },
                            {
                              area: isZh ? '文档 CAS 与服务端 HITL' : 'Document CAS & HITL Actions',
                              symbols: 'host.workspace.saveDocument, host.actions.requestAction / cancelAction',
                              notes: isZh
                                ? '乐观锁 CAS（expectedRevision + 强 If-Match）与有界幂等重放；敏感动作前缀强制服务端审批与一次性 SHA-256 approval_token，插件仅保留发起/取消权限。'
                                : 'Optimistic CAS (expectedRevision + strong If-Match) and bounded idempotency; sensitive action prefixes force server-side approval with single-use SHA-256 approval_token while plugins stay requester-only.',
                            },
                          ].map((row) => (
                            <TableRow key={row.area}>
                              <TableCell className="align-top py-2.5 text-xs font-medium text-foreground">
                                {row.area}
                              </TableCell>
                              <TableCell className="align-top py-2.5">
                                <code className="block break-all font-mono text-[11px] text-foreground/90">
                                  {row.symbols}
                                </code>
                              </TableCell>
                              <TableCell className="align-top py-2.5 text-xs leading-relaxed text-muted-foreground">
                                {row.notes}
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                  </CardContent>
                </Card>
              </section>
            )}

            {/* CHAPTER 2: Standalone App Template & Pure TS SDK */}
            {showChapter('sdk') && (
              <section data-testid="guide-section-sdk" className="min-w-0 space-y-4">
                <Card className="min-w-0 overflow-hidden border-border bg-card">
                  <CardHeader className="pb-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="outline" className="font-mono text-[10px] tabular-nums">
                        02
                      </Badge>
                      <CardTitle className="text-sm">
                        {isZh
                          ? '独立工作区应用模板（minimal-app）与零改造管理面复用'
                          : 'Standalone Workspace App Template (minimal-app) & Turnkey Consoles'}
                      </CardTitle>
                    </div>
                    <CardDescription className="text-xs leading-relaxed">
                      {isZh
                        ? '当需要构建完全独立的交互体验时，直接复制 apps/web/templates/minimal-app/ 起步（Vite 8 + React 19 + TypeScript），同时开箱即用保留上游 /tenant（租户管理台）、/admin（平台控制平面）与 /_public（公开分享与交接）SPA，无需重复开发治理后台。'
                        : 'Copy apps/web/templates/minimal-app/ to build a completely bespoke Vite 8 + React 19 workspace SPA while keeping upstream /tenant (Tenant Console), /admin (Platform Control Plane), and /_public (Share & Handoff) turnkey behind the standalone Node 26 BFF.'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4 pt-0">
                    <div className="grid grid-cols-[minmax(0,1fr)] gap-3 md:grid-cols-[repeat(3,minmax(0,1fr))]">
                      {[
                        {
                          title: isZh ? '自定义用户工作区' : 'Custom End-User SPA',
                          path: 'apps/web/templates/minimal-app/',
                          detail: isZh
                            ? '替换 BFF_STUDIO_DIST_DIR，自带主题/语言防闪烁初始化、同源 Cookie/CSRF 客户端与 SSE 流式对话。'
                            : 'Swap BFF_STUDIO_DIST_DIR with your own Vite 8 build; includes pre-paint theme/locale init, same-origin CSRF client, and SSE turn streaming.',
                        },
                        {
                          title: isZh ? '开箱保留租户管理台' : 'Turnkey Tenant Console',
                          path: '/tenant/* (dist/tenant-console/)',
                          detail: isZh
                            ? '免改造获得预算授权、模块与外部 MCP、技能编排、沙箱连接、预览与存储治理、应用切片及 API 面板。'
                            : 'Keep grants, governed modules & MCP, tenant skills, sandboxes, preview/storage policies, apps, and API docs out of the box.',
                        },
                        {
                          title: isZh ? '开箱保留平台控制平面' : 'Turnkey Control Plane',
                          path: '/admin/* (dist/control-plane/)',
                          detail: isZh
                            ? '跨租户生命周期、能力开通、模型 Provider/动态路由、动态 RBAC 与平台审计通过清单 JSON 与前端完全解耦。'
                            : 'Cross-tenant lifecycle, entitlements, providers/routing, dynamic RBAC, and audit stay decoupled via pure-JSON ui-capabilities.manifest.json.',
                        },
                      ].map((item) => (
                        <div
                          key={item.path}
                          className="flex min-w-0 flex-col gap-1.5 overflow-hidden rounded-lg border border-border bg-muted/20 p-3"
                        >
                          <div className="text-xs font-semibold text-foreground">{item.title}</div>
                          <code className="truncate font-mono text-[11px] text-muted-foreground">
                            {item.path}
                          </code>
                          <p className="text-xs leading-relaxed text-muted-foreground">{item.detail}</p>
                        </div>
                      ))}
                    </div>

                    <GuideCodeBlock
                      copyId="guide:minimal-app-cli"
                      title="apps/web/templates/minimal-app/ Quickstart"
                      language="bash"
                      code={GUIDE_SNIPPET_MINIMAL_APP_CLI}
                      copiedKey={copiedKey}
                      onCopy={handleCopy}
                      isZh={isZh}
                    />
                  </CardContent>
                </Card>

                {/* Pure TypeScript Platform SDK */}
                <Card className="min-w-0 overflow-hidden border-border bg-card">
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm">
                      {isZh
                        ? '纯 TypeScript 平台 SDK（apps/web/sdk/index.ts）'
                        : 'Pure TypeScript Platform SDK (apps/web/sdk/index.ts)'}
                    </CardTitle>
                    <CardDescription className="text-xs leading-relaxed">
                      {isZh
                        ? '严格零 React、零 React Router、零 studio.config.ts、零垂直插件包依赖，可在浏览器自定义框架或纯 Node 26 服务端直接导入复用。'
                        : 'Zero React, zero React Router, zero studio.config.ts, and zero vertical domain pack imports — usable directly in custom frontend frameworks or pure Node 26 runtimes.'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4 pt-0">
                    <GuideCodeBlock
                      copyId="guide:ts-sdk"
                      title="apps/web/sdk/index.ts — Complete Import Example"
                      language="ts"
                      code={GUIDE_SNIPPET_TS_SDK}
                      copiedKey={copiedKey}
                      onCopy={handleCopy}
                      isZh={isZh}
                    />

                    <div className="overflow-hidden rounded-lg border border-border">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead className="w-[34%]">{isZh ? 'SDK 导出符号' : 'SDK Export'}</TableHead>
                            <TableHead>{isZh ? '用途说明' : 'Responsibility'}</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {[
                            {
                              sym: 'parseOfficialPluginPackSelection / resolveEnabledOfficialPluginPackIds',
                              desc: isZh
                                ? '解析并 fail-closed 校验构建期 VITE_VERONICA_PLUGIN_PACKS 白名单。'
                                : 'Parse and fail-closed validate build-time VITE_VERONICA_PLUGIN_PACKS allowlists.',
                            },
                            {
                              sym: 'resolveAuthorizedStudioCapabilities',
                              desc: isZh
                                ? '集中执行租户/应用能力授权策略与 RBAC 权限裁剪（策略未就绪时全部默认拒绝）。'
                                : 'Centralized fail-closed capability & RBAC gating across skills, panels, renderers, and structured streams.',
                            },
                            {
                              sym: 'resolveCatalogEntryDisplay / resolveCatalogNoteText',
                              desc: isZh
                                ? '四层多语言目录标签解析器，依次匹配企业覆盖、作者 LocalizedText、平台词典与原始 ID。'
                                : '4-tier catalog display resolver honoring enterprise i18nOverrides, author LocalizedText, built-in dictionary, and raw ID fallback.',
                            },
                            {
                              sym: 'apiJson / consumeSseStream / fetchRuntimeConfig',
                              desc: isZh
                                ? '同源 BFF HTTP/CSRF 客户端、支持 AbortSignal 的 4 MiB 有界 SSE 流解析器与非敏感运行时配置读取。'
                                : 'Same-origin BFF HTTP/CSRF client, AbortSignal-aware 4 MiB bounded SSE parser, and non-secret runtime config loader.',
                            },
                            {
                              sym: 'StructuredStreamParser / reduceStructuredDocumentSnapshots',
                              desc: isZh
                                ? '增量 JSONL 围栏解析器与 CoW 多轮键值实体归约器，内置提交校验与幂等重放。'
                                : 'Incremental fenced JSONL parser and copy-on-write keyed-entity reducer with commit verification and idempotent replay.',
                            },
                          ].map((row) => (
                            <TableRow key={row.sym}>
                              <TableCell className="align-top py-2.5">
                                <code className="block break-all font-mono text-[11px] text-foreground">
                                  {row.sym}
                                </code>
                              </TableCell>
                              <TableCell className="align-top py-2.5 text-xs leading-relaxed text-muted-foreground">
                                {row.desc}
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                  </CardContent>
                </Card>
              </section>
            )}

            {/* CHAPTER 3: Backend Modules, External Skills & MCP */}
            {showChapter('backend-ext') && (
              <section data-testid="guide-section-backend-ext" className="min-w-0 space-y-4">
                {/* Custom Governed Modules */}
                <Card className="min-w-0 overflow-hidden border-border bg-card">
                  <CardHeader className="pb-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="outline" className="font-mono text-[10px] tabular-nums">
                        03
                      </Badge>
                      <CardTitle className="text-sm">
                        {isZh
                          ? '外部受治理后端模块（VERONICA_EXTRA_MODULES_DIR）'
                          : 'External Governed Backend Modules (VERONICA_EXTRA_MODULES_DIR)'}
                      </CardTitle>
                    </div>
                    <CardDescription className="text-xs leading-relaxed">
                      {isZh
                        ? '无需修改上游 modules/ 目录；通过 VERONICA_EXTRA_MODULES_DIR 挂载私有 Python 受治理模块，享受与内置模块完全一致的反遮蔽、符号链接拒绝、子进程隔离与 SHA-256 显式准入保护。'
                        : 'Mount custom governed Python modules outside upstream modules/ via VERONICA_EXTRA_MODULES_DIR with identical cross-root anti-shadowing, symlink rejection, subprocess isolation, and explicit SHA-256 admission.'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4 pt-0">
                    <GuideCodeBlock
                      copyId="guide:module-layout"
                      title="VERONICA_EXTRA_MODULES_DIR Layout & Admission"
                      language="bash"
                      code={GUIDE_SNIPPET_MODULE_LAYOUT}
                      copiedKey={copiedKey}
                      onCopy={handleCopy}
                      isZh={isZh}
                    />
                    <GuideCodeBlock
                      copyId="guide:module-manifest"
                      title="extensions/modules/invoice_audit_module/manifest.json"
                      language="json"
                      code={GUIDE_SNIPPET_MODULE_MANIFEST}
                      copiedKey={copiedKey}
                      onCopy={handleCopy}
                      isZh={isZh}
                    />
                    <div className="rounded-lg border border-border bg-muted/25 px-3.5 py-2.5 text-xs leading-relaxed text-muted-foreground">
                      <strong className="font-medium text-foreground">
                        {isZh ? '多语言与准入提示：' : 'Localization & Admission Notes: '}
                      </strong>
                      {isZh
                        ? 'display_name_i18n 与 description_i18n 完全可选，未配置时模块照常运行；所有外部模块永不自动准入，必须由租户管理员在「租户管理 -> 受治理模块（/tenant/modules）」或调用 /admit 接口校验 manifest_digest 与 entrypoint_sha256 后方可激活。'
                        : 'display_name_i18n and description_i18n are 100% optional — unlocalized manifests continue working identically. External modules are never auto-admitted; a tenant admin must explicitly admit them in Tenant Console (/tenant/modules) or via POST .../admit after SHA-256 verification.'}
                    </div>
                  </CardContent>
                </Card>

                {/* External Governed Declarative Skills */}
                <Card className="min-w-0 overflow-hidden border-border bg-card">
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm">
                      {isZh
                        ? '外部受治理声明式技能目录（VERONICA_EXTRA_SKILLS_DIR）'
                        : 'External Governed Declarative Skills (VERONICA_EXTRA_SKILLS_DIR)'}
                    </CardTitle>
                    <CardDescription className="text-xs leading-relaxed">
                      {isZh
                        ? '在不改动内置 5 项技能目录的前提下按需挂载下游声明式技能包：强制 ext.<namespace>.<name> 命名空间、O_NOFOLLOW 防符号链接读取、部署期 SHA-256 摘要钉扎（VERONICA_EXTRA_SKILLS_CATALOG_DIGEST）与默认拒绝授权白名单。'
                        : 'Mount external declarative skill packages without modifying built-in skills: enforces ext.<namespace>.<name> anti-shadowing, O_NOFOLLOW anti-symlink reads, mandatory VERONICA_EXTRA_SKILLS_CATALOG_DIGEST pinning, and default-deny tenant entitlements.'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4 pt-0">
                    <GuideCodeBlock
                      copyId="guide:external-skill"
                      title="VERONICA_EXTRA_SKILLS_DIR + SKILL.md + Digest Pinning"
                      language="yaml"
                      code={GUIDE_SNIPPET_EXTERNAL_SKILL}
                      copiedKey={copiedKey}
                      onCopy={handleCopy}
                      isZh={isZh}
                    />
                  </CardContent>
                </Card>

                {/* External MCP Server Registration & Offline OpenAPI CLI */}
                <Card className="min-w-0 overflow-hidden border-border bg-card">
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm">
                      {isZh
                        ? '外部 MCP 服务动态接入与离线 OpenAPI CLI 导出'
                        : 'External MCP Server Registration & Offline OpenAPI CLI Export'}
                    </CardTitle>
                    <CardDescription className="text-xs leading-relaxed">
                      {isZh
                        ? '无需改代码即可在租户管理台接入外部 MCP 工具服务，并可通过零依赖 Python CLI 离线导出完整 OpenAPI 3.1.0 契约用于 CI 变更比对与客户端代码生成。'
                        : 'Attach external MCP tool servers dynamically in Tenant Console without code changes, and export the complete OpenAPI 3.1.0 contract offline via the zero-dependency Python CLI.'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4 pt-0">
                    <div className="grid grid-cols-[minmax(0,1fr)] gap-3 md:grid-cols-[repeat(2,minmax(0,1fr))]">
                      <div className="min-w-0 space-y-1.5 rounded-lg border border-border bg-muted/20 p-3.5">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold text-foreground">
                            {isZh ? '外部 MCP 服务接入' : 'External MCP Servers'}
                          </span>
                          <code className="rounded border border-border bg-background px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                            /tenant/modules
                          </code>
                        </div>
                        <p className="text-xs leading-relaxed text-muted-foreground">
                          {isZh
                            ? '具备 module:manage 权限的租户管理员可在「受治理模块」页签下方的外部 MCP 面板动态登记受控 MCP 端点、配置逻辑凭据引用、同步工具投影并一键停用或吊销。'
                            : 'Tenant admins with module:manage can register governed external MCP endpoints, bind logical secret references, refresh tool projections, and disable or revoke them directly from /tenant/modules.'}
                        </p>
                      </div>
                      <div className="min-w-0 space-y-1.5 rounded-lg border border-border bg-muted/20 p-3.5">
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold text-foreground">
                            {isZh ? '离线 OpenAPI 3.1.0 导出' : 'Offline OpenAPI 3.1.0 CLI'}
                          </span>
                          <code className="rounded border border-border bg-background px-1.5 py-0.5 font-mono text-[10px] text-muted-foreground">
                            veronica.cli
                          </code>
                        </div>
                        <p className="text-xs leading-relaxed text-muted-foreground">
                          {isZh
                            ? '无需启动服务即可导出与 GET /openapi.json 完全一致的机器可执行契约文件，适用于 TypeScript/Go/Python SDK 生成与回归门禁校验。'
                            : 'Generate the exact OpenAPI 3.1.0 JSON served by GET /openapi.json without booting a server — ideal for CI contract diffing and typed SDK generation.'}
                        </p>
                      </div>
                    </div>

                    <GuideCodeBlock
                      copyId="guide:openapi-cli"
                      title="python3 -B -m veronica.cli export-openapi"
                      language="bash"
                      code={GUIDE_SNIPPET_OPENAPI_EXPORT}
                      copiedKey={copiedKey}
                      onCopy={handleCopy}
                      isZh={isZh}
                    />
                  </CardContent>
                </Card>
              </section>
            )}

            {/* CHAPTER 4: Headless Protocol Integration & 4-SPA Deployment */}
            {showChapter('protocol-deploy') && (
              <section data-testid="guide-section-protocol-deploy" className="min-w-0 space-y-4">
                {/* Headless OpenAI SDK & Server-Side Signing */}
                <Card className="min-w-0 overflow-hidden border-border bg-card">
                  <CardHeader className="pb-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="outline" className="font-mono text-[10px] tabular-nums">
                        04
                      </Badge>
                      <CardTitle className="text-sm">
                        {isZh
                          ? '无 UI 协议直连（OpenAI 兼容网关与服务端规范签名）'
                          : 'Headless Protocol Integration (OpenAI-Compatible Gateway & Server-Side Signing)'}
                      </CardTitle>
                    </div>
                    <CardDescription className="text-xs leading-relaxed">
                      {isZh
                        ? '后端服务与工作流引擎可直接对接 Veronica 的受治理 OpenAI 兼容网关与 MCP 端点，全程保留预算预留、动态模型路由与防篡改审计。严禁在浏览器中持有服务端签名密钥。'
                        : 'Backend services and automation pipelines can call Veronica directly via its governed OpenAI-compatible and MCP endpoints while retaining budget reservations, dynamic model routing, and tamper-evident audit. Never expose server-side signing keys to browsers.'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4 pt-0">
                    <div className="overflow-hidden rounded-lg border border-border">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead className="w-[46%]">{isZh ? '协议端点' : 'Protocol Route'}</TableHead>
                            <TableHead className="w-[20%]">{isZh ? '传输形态' : 'Transport'}</TableHead>
                            <TableHead>{isZh ? '签名与治理约束' : 'Signing & Governance'}</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {[
                            {
                              route: 'GET /v1/tenants/{tenant_id}/openai/v1/models',
                              transport: 'JSON',
                              notes: isZh
                                ? '列出当前租户已授权模型；强制校验租户/主体头与服务端签名。'
                                : 'Lists entitled tenant models; validates tenant/principal headers and server signature.',
                            },
                            {
                              route: 'POST /v1/tenants/{tenant_id}/openai/v1/chat/completions',
                              transport: 'JSON / SSE',
                              notes: isZh
                                ? '支持同步与 stream: true SSE；流式请求强制 X-Veronica-Sig-Version: 2 与 X-Veronica-Grant-Id。'
                                : 'Sync JSON and SSE stream: true; streaming enforces X-Veronica-Sig-Version: 2 and X-Veronica-Grant-Id.',
                            },
                            {
                              route: 'POST /v1/tenants/{tenant_id}/openai/v1/responses',
                              transport: 'JSON / SSE / WS',
                              notes: isZh
                                ? '受治理 OpenAI Responses API；同步、SSE 与 ASGI WebSocket 均强制服务端规范签名（禁用查询串传密）。'
                                : 'Governed OpenAI Responses API across JSON, SSE, and ASGI WebSocket; enforces canonical server-side signing (forbids query-string secrets).',
                            },
                            {
                              route: 'POST /v1/tenants/{tenant_id}/mcp',
                              transport: 'JSON-RPC',
                              notes: isZh
                                ? '统一暴露已准入受治理模块工具描述符，执行租户 RBAC 与策略门禁。'
                                : 'Exposes admitted governed module descriptors over MCP JSON-RPC with tenant RBAC enforcement.',
                            },
                          ].map((row) => (
                            <TableRow key={row.route}>
                              <TableCell className="align-top py-2.5">
                                <code className="block break-all font-mono text-[11px] text-foreground">
                                  {row.route}
                                </code>
                              </TableCell>
                              <TableCell className="align-top py-2.5">
                                <Badge variant="outline" className="font-mono text-[10px] text-muted-foreground">
                                  {row.transport}
                                </Badge>
                              </TableCell>
                              <TableCell className="align-top py-2.5 text-xs leading-relaxed text-muted-foreground">
                                {row.notes}
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>

                    <GuideCodeBlock
                      copyId="guide:openai-sigv2"
                      title="OpenAI SDK + X-Veronica-Sig-Version: 2 (Server-Side)"
                      language="ts"
                      code={GUIDE_SNIPPET_OPENAI_DIRECT}
                      copiedKey={copiedKey}
                      onCopy={handleCopy}
                      isZh={isZh}
                    />
                    <GuideCodeBlock
                      copyId="guide:sigv2-spec"
                      title="X-Veronica-Sig-Version: 2 Canonical Header Signing Specification"
                      language="text"
                      code={GUIDE_SNIPPET_SIGV2_SPEC}
                      copiedKey={copiedKey}
                      onCopy={handleCopy}
                      isZh={isZh}
                    />
                  </CardContent>
                </Card>

                {/* 4-SPA Topology: Co-Hosted vs Split-Origin */}
                <Card className="min-w-0 overflow-hidden border-border bg-card">
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm">
                      {isZh
                        ? '4-SPA 隔离部署拓扑（同源一体化 vs 分源边缘/内网隔离）'
                        : '4-SPA Isolated Deployment Topology (Co-Hosted vs Split-Origin)'}
                    </CardTitle>
                    <CardDescription className="text-xs leading-relaxed">
                      {isZh
                        ? '四套独立构建的 Vite 8 SPA 严格匹配「用户 -> 租户 -> 平台 -> 公开」安全边界；生产环境可将客户侧边缘节点设为 BFF_ENABLE_PLATFORM_API=0，将平台控制平面单独隔离在内网 VPN/mTLS 后方。'
                        : 'Four independently built Vite 8 SPAs mirror the User -> Tenant -> Platform -> Public security boundaries. Lock customer edge nodes to BFF_ENABLE_PLATFORM_API=0 and isolate the Control Plane behind internal VPN/mTLS.'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4 pt-0">
                    <div className="overflow-hidden rounded-lg border border-border">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead className="w-[20%]">{isZh ? 'SPA 入口' : 'SPA Package'}</TableHead>
                            <TableHead className="w-[14%]">{isZh ? '默认挂载' : 'Base Path'}</TableHead>
                            <TableHead className="w-[24%]">{isZh ? 'BFF 环境变量' : 'BFF Dist Env'}</TableHead>
                            <TableHead>{isZh ? '隔离姿态与部署定位' : 'Isolation & Deployment Role'}</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {[
                            {
                              spa: 'spa/studio',
                              base: '/',
                              env: 'BFF_STUDIO_DIST_DIR',
                              role: isZh
                                ? '终端用户工作区（/chat、/projects、/capabilities、/library、/ext/*）；零管理员与控制平面代码，可自由二次定制。'
                                : 'End-user Workspace (/chat, /projects, /capabilities, /library, /ext/*); zero console code, fully customizable.',
                            },
                            {
                              spa: 'spa/tenant-console',
                              base: '/tenant/',
                              env: 'BFF_TENANT_CONSOLE_DIST_DIR',
                              role: isZh
                                ? '客户租户自助管理台（含 /tenant/api-docs）；零 /api/platform/* 调用，可安全部署在 BFF_ENABLE_PLATFORM_API=0 客户边缘节点（分源设 VITE_TENANT_CONSOLE_BASE=/）。'
                                : 'Customer self-service Tenant Console (incl. /tenant/api-docs); zero /api/platform/* calls, safe on BFF_ENABLE_PLATFORM_API=0 customer edges (split-origin: VITE_TENANT_CONSOLE_BASE=/).',
                            },
                            {
                              spa: 'spa/control-plane',
                              base: '/admin/',
                              env: 'BFF_CONTROL_PLANE_DIST_DIR',
                              role: isZh
                                ? '纯粹跨租户平台运维面（含 /admin/api-docs）；部署于内网 VPN/mTLS 节点并开启 BFF_ENABLE_PLATFORM_API=1（分源设 VITE_CONTROL_PLANE_BASE=/）。'
                                : 'Pure cross-tenant Platform Ops plane (incl. /admin/api-docs); isolate behind internal VPN/mTLS with BFF_ENABLE_PLATFORM_API=1 (split-origin: VITE_CONTROL_PLANE_BASE=/).',
                            },
                            {
                              spa: 'spa/public-surfaces',
                              base: '/_public/',
                              env: 'BFF_PUBLIC_SURFACES_DIST_DIR',
                              role: isZh
                                ? '免登录公开分享与移动端媒体交接（/share/:token、/p/:token）；零工作区与管理台依赖，最小匿名攻击面。'
                                : 'Anonymous share and mobile media handoff (/share/:token, /p/:token); zero workspace or console dependencies.',
                            },
                          ].map((row) => (
                            <TableRow key={row.spa}>
                              <TableCell className="align-top py-2.5 font-mono text-xs font-medium text-foreground">
                                {row.spa}
                              </TableCell>
                              <TableCell className="align-top py-2.5 font-mono text-xs text-muted-foreground">
                                {row.base}
                              </TableCell>
                              <TableCell className="align-top py-2.5">
                                <code className="block break-all font-mono text-[11px] text-foreground/90">
                                  {row.env}
                                </code>
                              </TableCell>
                              <TableCell className="align-top py-2.5 text-xs leading-relaxed text-muted-foreground">
                                {row.role}
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>

                    <GuideCodeBlock
                      copyId="guide:split-origin-deploy"
                      title="Co-Hosted vs Split-Origin BFF Profiles"
                      language="bash"
                      code={GUIDE_SNIPPET_SPLIT_ORIGIN_DEPLOY}
                      copiedKey={copiedKey}
                      onCopy={handleCopy}
                      isZh={isZh}
                    />
                  </CardContent>
                </Card>

                {/* Repository Documentation Map */}
                <Card className="min-w-0 overflow-hidden border-border bg-card">
                  <CardHeader className="pb-3">
                    <CardTitle className="text-sm">
                      {isZh ? '仓库权威开发文档索引' : 'Repository Documentation Map'}
                    </CardTitle>
                    <CardDescription className="text-xs">
                      {isZh
                        ? '以下文档直接随代码仓库版本化维护，可离线查阅完整契约、升级 SOP 与架构规范。'
                        : 'Versioned alongside the codebase for offline reference across contracts, upgrade SOPs, and architecture specs.'}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="pt-0">
                    <div className="overflow-hidden rounded-lg border border-border">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead className="w-[44%]">{isZh ? '仓库文档路径' : 'Repository Document Path'}</TableHead>
                            <TableHead>{isZh ? '核心涵盖内容' : 'Scope & Topics'}</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {[
                            {
                              path: 'docs/WEB_DEVELOPER_GUIDE.zh-CN.md',
                              altPath: 'docs/WEB_DEVELOPER_GUIDE.md',
                              desc: isZh
                                ? 'Web 应用模板开发手册：4-SPA 边界、BFF 与 SSE 线协议、防抖动布局基线与部署拓扑。'
                                : 'Web application template guide: 4-SPA boundaries, BFF & SSE wire protocol, layout stability, and deployment.',
                            },
                            {
                              path: 'docs/EXTENSION_SDK_GUIDE.zh-CN.md',
                              altPath: 'docs/EXTENSION_SDK_GUIDE.md',
                              desc: isZh
                                ? '扩展 SDK 实战手册：StudioPluginHost、文档 CAS 与 HITL 动作、CoW 流、无脚本预览、二维码交接与外部模块/技能。'
                                : 'Extension SDK manual: StudioPluginHost, document CAS & HITL actions, CoW streams, scriptless preview, QR handoff, modules & skills.',
                            },
                            {
                              path: 'docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md',
                              altPath: 'docs/PLATFORM_EXTENSION_FOUNDATION.md',
                              desc: isZh
                                ? '平台扩展底座能力总账与诚实成熟度边界（同步受 tools/platform_foundation_registry.py 门禁保护）。'
                                : 'Authoritative platform foundation ledger and honest maturity boundaries (synced with tools/platform_foundation_registry.py).',
                            },
                            {
                              path: 'docs/BUSINESS_DEVELOPMENT_GUIDE.md',
                              altPath: 'apps/web/extensions/index.ts',
                              desc: isZh
                                ? '下游业务二次开发与上游零冲突合并 SOP、扩展区所有权契约与安全治理红线。'
                                : 'Downstream secondary development contract, zero-conflict upstream merge SOP, and governance redlines.',
                            },
                            {
                              path: 'docs/BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md',
                              altPath: 'docs/BROWSER_CONNECTOR_ARCHITECTURE.md',
                              desc: isZh
                                ? '统一双模式浏览器架构：云端沙箱浏览器与本地浏览器连接器安全通道设计。'
                                : 'Unified two-mode browser architecture: cloud sandbox browsing and local browser connector security channel.',
                            },
                            {
                              path: 'docs/OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md',
                              altPath: 'docs/OBSERVABILITY_OTLP_LANGFUSE.md',
                              desc: isZh
                                ? '零 PII 遥测与 OTLP / Langfuse 导出边界、封闭词表规范与防漂移校验。'
                                : 'Zero-PII telemetry and OTLP / Langfuse export boundaries, closed vocabularies, and drift gates.',
                            },
                          ].map((doc) => (
                            <TableRow key={doc.path}>
                              <TableCell className="align-top py-2.5">
                                <code className="block break-all font-mono text-[11px] font-medium text-foreground">
                                  {doc.path}
                                </code>
                                <code className="mt-0.5 block break-all font-mono text-[10px] text-muted-foreground">
                                  {doc.altPath}
                                </code>
                              </TableCell>
                              <TableCell className="align-top py-2.5 text-xs leading-relaxed text-muted-foreground">
                                {doc.desc}
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </div>
                  </CardContent>
                </Card>
              </section>
            )}

            {/* Chapter Stepper Footer (when browsing one chapter at a time) */}
            {guideChapter !== 'all' && (prevChapter || nextChapter) && (
              <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                {prevChapter ? (
                  <Button
                    type="button"
                    variant="outline"
                    size="xs"
                    onClick={() => selectGuideChapter(prevChapter.id)}
                    className="h-8 gap-1.5 text-xs transition-colors"
                  >
                    <ArrowLeft className="size-3.5 shrink-0" aria-hidden="true" />
                    <span className="font-mono text-[10px] text-muted-foreground tabular-nums">
                      {prevChapter.num}
                    </span>
                    <span>{pickLocalized(prevChapter.label, locale)}</span>
                  </Button>
                ) : (
                  <span />
                )}
                {nextChapter ? (
                  <Button
                    type="button"
                    variant="outline"
                    size="xs"
                    onClick={() => selectGuideChapter(nextChapter.id)}
                    className="h-8 gap-1.5 text-xs transition-colors"
                  >
                    <span className="font-mono text-[10px] text-muted-foreground tabular-nums">
                      {nextChapter.num}
                    </span>
                    <span>{pickLocalized(nextChapter.label, locale)}</span>
                    <ArrowRight className="size-3.5 shrink-0" aria-hidden="true" />
                  </Button>
                ) : null}
              </div>
            )}
          </div>
        );
      })()}
    </div>
  );
}

export default ApiReferencePanel;
