import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertCircle,
  BookOpen,
  Boxes,
  Check,
  ChevronDown,
  ChevronRight,
  Code2,
  Copy,
  Download,
  FileCode2,
  Layers,
  Lock,
  Radio,
  RefreshCw,
  Search,
  Server,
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
export type ApiReferenceSubView = 'backend' | 'bff' | 'sdk';
export type HttpMethodUpper = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE' | 'HEAD' | 'OPTIONS';
export type MethodFilterValue = 'ALL' | 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE';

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
  initialSubView?: ApiReferenceSubView;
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
 * `X-Studio-Csrf-Token` header for mutating calls (never exposing backend Sig v2 keys to browsers).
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
      '// Call directly from server-side services using Sig v2 credentials.',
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

/**
 * Built-in monochrome Developer & API Reference panel shared between Tenant Console (`scope="tenant"`)
 * and Platform Control Plane (`scope="platform"`). Consumes `GET /api/dev/openapi?scope=<scope>`
 * with zero external CDNs and strict bundle isolation.
 */
export function ApiReferencePanel({
  scope = 'tenant',
  tenantId,
  principalId,
  initialData = null,
  initialSubView = 'backend',
  className,
}: ApiReferencePanelProps) {
  const { locale } = useI18n();
  const isZh = locale === 'zh-CN';
  const isZhRef = useRef(isZh);
  isZhRef.current = isZh;

  const [data, setData] = useState<DevOpenApiResponse | null>(initialData);
  const [loading, setLoading] = useState<boolean>(initialData === null);
  const [error, setError] = useState<string | null>(null);

  const [subView, setSubView] = useState<ApiReferenceSubView>(initialSubView);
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
  const developerSurfaces = useMemo<readonly DeveloperSurfaceEntry[]>(() => {
    if (Array.isArray(data?.developer_surfaces) && data.developer_surfaces.length > 0) {
      return data.developer_surfaces;
    }
    return DEFAULT_DEVELOPER_SURFACES;
  }, [data]);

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

  if (loading && !data && !error) {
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
                  {isZh ? '开发者与 API 参考' : 'Developer & API Reference'}
                </h2>
              </div>
              <p className="text-xs leading-relaxed text-muted-foreground">
                {isZh
                  ? '实时 OpenAPI 3.1.0 运行时契约、同源 BFF 路由目录、SSE 流式协议与零耦合 SDK 自主定制入口。'
                  : 'Live OpenAPI 3.1.0 runtime contract, same-origin BFF route catalog, SSE protocol reference, and self-service SDK entrypoints.'}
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
      {error && (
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
        aria-label={isZh ? 'API 参考视图切换' : 'API Reference Views'}
        className="inline-flex max-w-full flex-wrap items-center gap-1 rounded-lg border border-border/70 bg-muted/40 p-1"
      >
        {(
          [
            {
              id: 'backend' as const,
              icon: Server,
              label: isZh ? '后端运行时 API（OpenAPI 3.1.0）' : 'Backend Runtime API (OpenAPI 3.1.0)',
              count: operations.length,
            },
            {
              id: 'bff' as const,
              icon: Radio,
              label: isZh ? 'BFF 路由与 SSE 协议（/api/*）' : 'BFF Routes & SSE Protocol (/api/*)',
              count: bffRoutes.length,
            },
            {
              id: 'sdk' as const,
              icon: Code2,
              label: isZh ? '自主定制与 SDK 入口' : 'Customization & SDK Entrypoints',
              count: developerSurfaces.length,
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
              onClick={() => setSubView(tabItem.id)}
              className={cn(
                'inline-flex cursor-pointer items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium whitespace-nowrap transition-colors outline-none focus-visible:ring-2 focus-visible:ring-ring/50',
                active
                  ? 'bg-background text-foreground shadow-xs border border-border/70'
                  : 'border border-transparent text-muted-foreground hover:text-foreground',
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
                                {isZh ? '后端 cURL (Sig v2)' : 'Backend cURL (Sig v2)'}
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

      {/* Sub-View 3: Customization & SDK Entrypoints */}
      {subView === 'sdk' && (
        <div role="tabpanel" data-testid="api-ref-panel-sdk" className="min-w-0 space-y-4">
          <div className="grid grid-cols-[minmax(0,1fr)] gap-4 lg:grid-cols-[repeat(2,minmax(0,1fr))]">
            {developerSurfaces.map((surface) => {
              const surfaceKey = `surface:${surface.id}`;
              const titleText = pickLocalized(surface.title, locale) || surface.id;
              const summaryText = pickLocalized(surface.summary, locale);
              return (
                <Card
                  key={surface.id}
                  className="flex min-w-0 flex-col overflow-hidden border-border bg-card"
                >
                  <CardHeader className="pb-3">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex min-w-0 flex-1 items-start gap-2.5">
                        <span className="mt-0.5 inline-flex size-7 shrink-0 items-center justify-center rounded-md border border-border/70 bg-muted/55 text-foreground/80">
                          {surface.id.includes('cli') || surface.id.includes('backend') ? (
                            <Terminal className="size-3.5" aria-hidden="true" />
                          ) : surface.id.includes('template') || surface.id.includes('minimal') ? (
                            <Layers className="size-3.5" aria-hidden="true" />
                          ) : (
                            <FileCode2 className="size-3.5" aria-hidden="true" />
                          )}
                        </span>
                        <div className="min-w-0 flex-1 space-y-1">
                          <CardTitle className="truncate text-sm">{titleText}</CardTitle>
                          <code className="block truncate font-mono text-[11px] text-muted-foreground">
                            {surface.path}
                          </code>
                        </div>
                      </div>
                      <Button
                        type="button"
                        variant="outline"
                        size="xs"
                        onClick={() =>
                          void handleCopy(surfaceKey, surface.snippet, ` ${titleText}`, titleText)
                        }
                        className="h-7 shrink-0 gap-1.5 text-xs transition-colors"
                      >
                        {copiedKey === surfaceKey ? (
                          <Check className="size-3 shrink-0" aria-hidden="true" />
                        ) : (
                          <Copy className="size-3 shrink-0" aria-hidden="true" />
                        )}
                        <span>{isZh ? '复制' : 'Copy'}</span>
                      </Button>
                    </div>
                  </CardHeader>
                  <CardContent className="flex min-w-0 flex-1 flex-col justify-between gap-3 pt-0">
                    {summaryText && (
                      <p className="text-xs leading-relaxed text-muted-foreground">{summaryText}</p>
                    )}
                    <pre className="min-w-0 overflow-x-auto rounded-lg border border-border bg-muted/35 px-3.5 py-3 font-mono text-xs leading-relaxed text-foreground">
                      <code>{surface.snippet}</code>
                    </pre>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

export default ApiReferencePanel;
