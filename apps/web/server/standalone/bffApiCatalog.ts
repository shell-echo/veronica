/**
 * Declarative browser-facing BFF API catalog, SSE event protocol catalog,
 * official developer self-service surfaces, and fail-closed OpenAPI 3.1.0 scope filter.
 *
 * Pure zero-dependency TypeScript module shared by `GET /api/dev/openapi` and standalone BFF tests.
 */

export type OpenApiScope = 'tenant' | 'platform';

export interface LocalizedText {
  readonly en: string;
  readonly 'zh-CN': string;
}

export type BffApiRouteGroup =
  | 'system'
  | 'auth'
  | 'tenant'
  | 'platform'
  | 'streaming'
  | 'public'
  | 'connector'
  | 'developer';

export type BffApiAuthTier =
  | 'public'
  | 'session'
  | 'session+csrf'
  | 'platform-admin'
  | 'share-token'
  | 'handoff-token'
  | 'connector-bearer';

export type BffFeatureGate = 'platformApi' | 'connectorChannel';

export interface BffApiRouteDefinition {
  readonly methods: readonly string[];
  readonly path: string;
  readonly group: BffApiRouteGroup;
  readonly authTier: BffApiAuthTier;
  readonly enabled: boolean;
  readonly summary: LocalizedText;
  readonly upstreamMapping?: string;
  readonly featureGate?: BffFeatureGate;
}

export interface BffApiRouteEntry {
  methods: string[];
  path: string;
  group: BffApiRouteGroup;
  authTier: BffApiAuthTier;
  enabled: boolean;
  summary: LocalizedText;
  upstreamMapping?: string;
}

export interface SseStreamEventEntry {
  readonly event: string;
  readonly summary: LocalizedText;
}

export interface DeveloperSdkSurfaceEntry {
  readonly id: string;
  readonly title: LocalizedText;
  readonly path: string;
  readonly summary: LocalizedText;
  readonly snippet: string;
}

export interface DevOpenApiResponse {
  effective_scope: OpenApiScope;
  platform_api_enabled: boolean;
  connector_channel_enabled: boolean;
  backend_openapi: Record<string, unknown>;
  bff_routes: BffApiRouteEntry[];
  sse_events: readonly SseStreamEventEntry[];
  developer_surfaces: readonly DeveloperSdkSurfaceEntry[];
}

/**
 * Authoritative catalog of browser-facing routes mounted by the standalone Node 26 BFF.
 * Reflects the actual handlers wired in `apps/web/server/standalone/router.ts`.
 */
export const BFF_API_ROUTES: readonly BffApiRouteDefinition[] = Object.freeze([
  {
    methods: ['GET', 'HEAD'],
    path: '/healthz',
    group: 'system',
    authTier: 'public',
    enabled: true,
    summary: {
      en: 'Standalone BFF liveness probe and active platform-API gate flag',
      'zh-CN': '独立 BFF 存活探针及平台 API 开关状态',
    },
    upstreamMapping: 'Local BFF handler (no upstream call)',
  },
  {
    methods: ['GET', 'HEAD'],
    path: '/diagram-library',
    group: 'system',
    authTier: 'public',
    enabled: true,
    summary: {
      en: 'Cached base64-encoded Mermaid bundle for sandboxed diagram rendering',
      'zh-CN': '用于隔离沙盒图表渲染的缓存 Base64 Mermaid 依赖包',
    },
    upstreamMapping: 'Local BFF static asset cache',
  },
  {
    methods: ['GET', 'HEAD'],
    path: '/api/config',
    group: 'system',
    authTier: 'public',
    enabled: true,
    summary: {
      en: 'Non-secret runtime client configuration (preview origin, control plane URL, feature gates)',
      'zh-CN': '非敏感客户端运行时配置（隔离预览源、控制面入口与特性开关）',
    },
    upstreamMapping: 'Local BFF runtime config (zero secrets)',
  },
  {
    methods: ['GET', 'HEAD'],
    path: '/api/config/ui-capabilities',
    group: 'system',
    authTier: 'public',
    enabled: true,
    summary: {
      en: 'Validated pure-JSON UI capability manifest (registered skills and extensions)',
      'zh-CN': '经严格校验的纯 JSON 前端能力清单（已注册技能与扩展）',
    },
    upstreamMapping: 'Local BFF ui-capabilities.manifest.json',
  },
  {
    methods: ['GET'],
    path: '/api/auth/session',
    group: 'auth',
    authTier: 'public',
    enabled: true,
    summary: {
      en: 'Inspect current Studio session, CSRF token, live tenant/platform RBAC permissions, and backend health',
      'zh-CN': '查询当前 Studio 会话、CSRF 令牌、实时租户/平台 RBAC 权限与后端健康状态',
    },
    upstreamMapping:
      'GET /health, /ready, /v1/tenants/{tenant_id}/rbac/whoami, /v1/platform/whoami',
  },
  {
    methods: ['POST'],
    path: '/api/auth/login',
    group: 'auth',
    authTier: 'public',
    enabled: true,
    summary: {
      en: 'Authenticate via configured AuthProvider (same-origin verified) and mint HttpOnly session cookie',
      'zh-CN': '通过已配置的 AuthProvider 执行登录（同源校验）并签发 HttpOnly 会话 Cookie',
    },
    upstreamMapping:
      'AuthProvider -> GET /v1/tenants/{tenant_id}/rbac/whoami & /v1/platform/whoami',
  },
  {
    methods: ['POST'],
    path: '/api/auth/logout',
    group: 'auth',
    authTier: 'session+csrf',
    enabled: true,
    summary: {
      en: 'Revoke active BFF session ID immediately and clear HttpOnly session cookie',
      'zh-CN': '立即吊销当前 BFF 会话并清除 HttpOnly 会话 Cookie',
    },
    upstreamMapping: 'Local BFF session revocation map',
  },
  {
    methods: ['GET'],
    path: '/api/auth/oidc/start',
    group: 'auth',
    authTier: 'public',
    enabled: true,
    summary: {
      en: 'Initiate OIDC Authorization Code + PKCE login redirect with signed transaction cookie',
      'zh-CN': '发起 OIDC 授权码 + PKCE 登录跳转并写入签名事务 Cookie',
    },
    upstreamMapping: 'External OIDC Identity Provider',
  },
  {
    methods: ['GET'],
    path: '/api/auth/oidc/callback',
    group: 'auth',
    authTier: 'public',
    enabled: true,
    summary: {
      en: 'Verify OIDC callback state/nonce/PKCE, resolve policy versions, and issue Studio session cookie',
      'zh-CN': '校验 OIDC 回调 state/nonce/PKCE、同步策略版本并签发 Studio 会话 Cookie',
    },
    upstreamMapping: 'External OIDC Identity Provider -> Veronica RBAC whoami',
  },
  {
    methods: ['GET', 'HEAD', 'POST', 'PUT', 'PATCH', 'DELETE'],
    path: '/api/tenant/[...path]',
    group: 'tenant',
    authTier: 'session+csrf',
    enabled: true,
    summary: {
      en: 'Sig v2 signed tenant API proxy covering sessions, documents, actions, chunked uploads, sandbox files, preview streams, artifacts, and storage',
      'zh-CN':
        'Sig v2 签名租户 API 代理，覆盖会话、文档、动作审批、分块上传、沙盒文件、预览流、产物下载与外部存储',
    },
    upstreamMapping: '/v1/tenants/{tenant_id}/{path} (Sig v2 signed; raw body & Range streaming)',
  },
  {
    methods: ['GET', 'POST', 'PATCH', 'PUT', 'DELETE'],
    path: '/api/platform/[...path]',
    group: 'platform',
    authTier: 'platform-admin',
    enabled: true,
    featureGate: 'platformApi',
    summary: {
      en: 'Sig v2 signed Platform Control Plane proxy (hard-blocked with 403 at edge when BFF_ENABLE_PLATFORM_API=0)',
      'zh-CN':
        'Sig v2 签名平台控制面代理（当 BFF_ENABLE_PLATFORM_API=0 时在 BFF 边缘强制 403 拦截）',
    },
    upstreamMapping: '/v1/platform/{path} (Sig v2 signed; platform RBAC enforced)',
  },
  {
    methods: ['POST'],
    path: '/api/stream/[...path]',
    group: 'streaming',
    authTier: 'session+csrf',
    enabled: true,
    summary: {
      en: 'Zero-buffer SSE proxy with abort propagation for agent session turns and OpenAI-compatible streams',
      'zh-CN': '零缓冲 SSE 流式代理（支持客户端断连取消传播），覆盖 Agent 会话流与 OpenAI 兼容流',
    },
    upstreamMapping:
      '/v1/tenants/{tenant_id}/{agent/sessions/{session_id}/turns/stream | openai/v1/chat/completions | openai/v1/responses}',
  },
  {
    methods: ['GET', 'HEAD', 'POST'],
    path: '/api/share/[token]/[[...path]]',
    group: 'public',
    authTier: 'share-token',
    enabled: true,
    summary: {
      en: 'Rate-limited public share viewer, passcode unlock, and Range-streamed shared item preview proxy',
      'zh-CN': '带限流的公开分享查看、口令解锁与分段流式预览代理',
    },
    upstreamMapping: '/v1/public/shares/{token}/{path} (Sig v2 BFF-signed)',
  },
  {
    methods: ['GET'],
    path: '/api/handoff/[token]',
    group: 'public',
    authTier: 'handoff-token',
    enabled: true,
    summary: {
      en: 'Fetch redacted metadata for an isolated mobile/external media handoff token',
      'zh-CN': '获取隔离移动端/外部媒体交接令牌的脱敏元数据',
    },
    upstreamMapping: 'GET /v1/public/handoff/{token} (Sig v2 BFF-signed)',
  },
  {
    methods: ['POST'],
    path: '/api/handoff/[token]/prepare',
    group: 'public',
    authTier: 'handoff-token',
    enabled: true,
    summary: {
      en: 'Mint short-lived per-slot media capability tokens bounded by parent handoff budget',
      'zh-CN': '按父交接预算签发短生命周期分槽位媒体访问能力令牌',
    },
    upstreamMapping: 'POST /v1/public/handoff/{token}/prepare (Sig v2 BFF-signed)',
  },
  {
    methods: ['GET', 'HEAD'],
    path: '/api/handoff/media/[cap]/[filename]',
    group: 'public',
    authTier: 'handoff-token',
    enabled: true,
    summary: {
      en: 'Stream verified PNG/JPEG handoff media bytes with Range support and strict MIME checks',
      'zh-CN': '带 Range 分段与严格 MIME 校验的 PNG/JPEG 交接媒体流式下载',
    },
    upstreamMapping: 'GET|HEAD /v1/public/handoff/media/{cap}/{filename} (Sig v2 BFF-signed)',
  },
  {
    methods: ['GET', 'POST', 'DELETE', 'OPTIONS'],
    path: '/api/connector/*',
    group: 'connector',
    authTier: 'connector-bearer',
    enabled: false,
    featureGate: 'connectorChannel',
    summary: {
      en: 'Opt-in, default-OFF MV3 browser extension connector channel with strict extension-origin pinning and Bearer revocation',
      'zh-CN':
        '默认关闭的可选 MV3 浏览器扩展连接器通道（严格钉扎扩展源与短生命周期 Bearer 令牌吊销）',
    },
    upstreamMapping:
      'Local BFF connector channel (/health, /session, /revoke-all, /events, /actions)',
  },
  {
    methods: ['GET', 'HEAD'],
    path: '/api/dev/openapi',
    group: 'developer',
    authTier: 'session',
    enabled: true,
    summary: {
      en: 'Authenticated scope-filtered OpenAPI 3.1.0 contract, live BFF route catalog, SSE event protocol, and SDK surfaces',
      'zh-CN': '需鉴权的按视角裁剪 OpenAPI 3.1.0 契约、实时 BFF 路由目录、SSE 协议与 SDK 入口',
    },
    upstreamMapping:
      'GET /openapi.json (filtered by RBAC & BFF_ENABLE_PLATFORM_API) + BFF catalog',
  },
]);

/**
 * Resolve dynamic `enabled` flags for all browser-facing BFF routes.
 */
export function resolveBffApiRoutes(flags: {
  platformApiEnabled: boolean;
  connectorChannelEnabled: boolean;
}): BffApiRouteEntry[] {
  return BFF_API_ROUTES.map((route) => {
    let enabled = route.enabled;
    if (route.featureGate === 'platformApi') {
      enabled = Boolean(flags.platformApiEnabled);
    } else if (route.featureGate === 'connectorChannel') {
      enabled = Boolean(flags.connectorChannelEnabled);
    }
    return {
      methods: [...route.methods],
      path: route.path,
      group: route.group,
      authTier: route.authTier,
      enabled,
      summary: { en: route.summary.en, 'zh-CN': route.summary['zh-CN'] },
      ...(route.upstreamMapping ? { upstreamMapping: route.upstreamMapping } : {}),
    };
  });
}

/**
 * Verified Server-Sent Events (SSE) catalog for
 * `POST /api/stream/agent/sessions/{session_id}/turns/stream`.
 */
export const SSE_STREAM_EVENTS: readonly SseStreamEventEntry[] = Object.freeze([
  {
    event: 'agent_start',
    summary: {
      en: 'Agent run initialized with run_id, session_id, turn_id, active model, and stream_mode',
      'zh-CN': 'Agent 运行启动，携带 run_id、session_id、turn_id、目标模型与 stream_mode',
    },
  },
  {
    event: 'turn_start',
    summary: {
      en: 'Individual LLM turn started along with live context_budget snapshot',
      'zh-CN': '单轮 LLM 推理开始，并附带当前 context_budget 上下文预算快照',
    },
  },
  {
    event: 'thinking_delta',
    summary: {
      en: 'Incremental model reasoning/thinking delta when exposed by the provider profile',
      'zh-CN': '模型推理思考过程增量片段（仅在模型配置允许时输出）',
    },
  },
  {
    event: 'text_delta',
    summary: {
      en: 'Incremental assistant response text chunk streamed directly from the model adapter',
      'zh-CN': '模型适配器实时流式输出的助手文本增量片段',
    },
  },
  {
    event: 'tool_call_delta',
    summary: {
      en: 'Incremental partial tool-call name or JSON argument delta during generation',
      'zh-CN': '模型生成阶段的工具调用名称或 JSON 参数增量片段',
    },
  },
  {
    event: 'tool_call_start',
    summary: {
      en: 'Governed tool execution started (tool_call_id, tool_name, validated arguments)',
      'zh-CN': '受治理工具开始执行（含 tool_call_id、tool_name 与校验后的参数）',
    },
  },
  {
    event: 'tool_result',
    summary: {
      en: 'Governed tool execution completed with structured ok/error output payload',
      'zh-CN': '受治理工具执行完成并返回结构化成功或错误输出',
    },
  },
  {
    event: 'tool_call_recovered',
    summary: {
      en: 'Orchestrator automatically recovered a malformed or interrupted tool call payload',
      'zh-CN': '编排器自动修复异常或中断的工具调用载荷',
    },
  },
  {
    event: 'plan_update',
    summary: {
      en: 'Structured session execution plan steps and progress states updated',
      'zh-CN': '结构化会话执行计划步骤与进度状态更新',
    },
  },
  {
    event: 'context_compacted',
    summary: {
      en: 'Session context history compacted and durable checkpoint recorded',
      'zh-CN': '会话上下文窗口已压缩并持久化检查点',
    },
  },
  {
    event: 'artifact_published',
    summary: {
      en: 'New deliverable artifact revision registered (delivery_id, revision_id)',
      'zh-CN': '新交付产物版本已发布登记（含 delivery_id 与 revision_id）',
    },
  },
  {
    event: 'artifact_status_changed',
    summary: {
      en: 'Published deliverable artifact verification or branch-association status reconciled',
      'zh-CN': '已发布交付产物的校验状态或分支关联状态更新对账',
    },
  },
  {
    event: 'loop_warning',
    summary: {
      en: 'Non-fatal advisory emitted when repeated tool-call loop patterns are detected',
      'zh-CN': '检测到重复工具调用循环模式时发出的非致命预警',
    },
  },
  {
    event: 'loop_blocked',
    summary: {
      en: 'Runaway or repetitive tool-call loop halted by runtime loop guardrails',
      'zh-CN': '运行时循环护栏强制阻断重复或失控的工具调用循环',
    },
  },
  {
    event: 'completion_gate',
    summary: {
      en: 'Completion and deliverable quality gate evaluation outcome before finalizing run',
      'zh-CN': '任务结束前的完成度与产物质量门禁评估结果',
    },
  },
  {
    event: 'turn_end',
    summary: {
      en: 'Individual LLM turn finished with token usage and finish_reason',
      'zh-CN': '单轮 LLM 推理结束，返回本轮 Token 用量与 finish_reason',
    },
  },
  {
    event: 'agent_end',
    summary: {
      en: 'Full agent run completed with final turn_result, token_usage_summary, and model_resolution',
      'zh-CN': '完整 Agent 运行结束，携带最终 turn_result、用量汇总与 model_resolution 路由回执',
    },
  },
  {
    event: 'cancelled',
    summary: {
      en: 'Agent run terminated cleanly after explicit cancellation or client disconnect',
      'zh-CN': '因显式取消请求或客户端断开连接而安全终止运行',
    },
  },
  {
    event: 'error',
    summary: {
      en: 'Terminal error event carrying a sanitized machine-readable error code',
      'zh-CN': '携带脱敏机器可读错误码的终止异常事件',
    },
  },
  {
    event: 'done',
    summary: {
      en: 'Final SSE stream sentinel frame (`data: [DONE]`) closing the event stream',
      'zh-CN': '流结束哨兵帧（`data: [DONE]`），标志本次 SSE 响应完毕',
    },
  },
]);

/**
 * Concise catalog of the 4 official self-service developer & customization surfaces.
 */
export const DEVELOPER_SDK_SURFACES: readonly DeveloperSdkSurfaceEntry[] = Object.freeze([
  {
    id: 'extension-overlay',
    title: {
      en: 'Downstream Studio Extension Overlay',
      'zh-CN': '下游工作台扩展挂载区',
    },
    path: 'apps/web/extensions/index.ts',
    summary: {
      en: 'Upgrade-safe zone for custom branding, domain plugins, slash skills, artifact renderers, /ext/<slug> pages, and additive HITL policy (apps/web/extensions/policy.ts).',
      'zh-CN':
        '零冲突升级扩展区：注册自定义品牌、领域插件、斜杠技能、产物渲染器、/ext/<slug> 页面以及增量 HITL 审批策略（apps/web/extensions/policy.ts）。',
    },
    snippet: [
      "import { defineStudioExtension } from '../plugins/registry.ts';",
      '',
      'export const studioExtension = defineStudioExtension({',
      '  includeStarterTemplates: true,',
      '  plugins: [/* domain plugins */],',
      '  pages: [/* /ext/<slug> pages */],',
      '});',
    ].join('\n'),
  },
  {
    id: 'platform-sdk',
    title: {
      en: 'Pure-TypeScript Platform Foundation SDK',
      'zh-CN': '纯 TypeScript 平台底座 SDK',
    },
    path: 'apps/web/sdk/index.ts',
    summary: {
      en: 'Zero-React, domain-neutral TypeScript entry barrel exporting CAP-01..CAP-14 primitives: plugin authorization, CoW stream parser, scriptless preview guard, offline QR encoder, manifest validation, and BFF clients.',
      'zh-CN':
        '零 React、领域无关的纯 TS 入口，导出 CAP-01..CAP-14 平台底座原语：插件鉴权、CoW 流式解析器、无脚本预览守卫、离线二维码编码、能力清单校验与 BFF 客户端。',
    },
    snippet: [
      'import {',
      '  apiJson,',
      '  fetchRuntimeConfig,',
      '  StructuredStreamParser,',
      '  resolveAuthorizedStudioCapabilities,',
      "} from './apps/web/sdk/index.ts';",
    ].join('\n'),
  },
  {
    id: 'minimal-spa-template',
    title: {
      en: 'Minimal Custom Vite SPA Starter',
      'zh-CN': '最小可复制自定义 Vite SPA 模板',
    },
    path: 'apps/web/templates/minimal-app/',
    summary: {
      en: 'Standalone copyable Vite 8 + React 19 + TypeScript app starter built directly on the Veronica BFF session, /api/config, /api/tenant/*, and /api/stream/* contracts.',
      'zh-CN':
        '独立可复制的 Vite 8 + React 19 + TypeScript 应用启动模板，直接对接 Veronica BFF 会话、/api/config、/api/tenant/* 与 /api/stream/* 契约。',
    },
    snippet: [
      'cp -R apps/web/templates/minimal-app my-veronica-app',
      'cd my-veronica-app && pnpm install && pnpm dev',
    ].join('\n'),
  },
  {
    id: 'backend-cli-and-extensions',
    title: {
      en: 'OpenAPI CLI Export, Governed Modules & External Skills',
      'zh-CN': 'OpenAPI 命令行导出、受治理模块与外部技能目录',
    },
    path: 'veronica export-openapi | VERONICA_EXTRA_MODULES_DIR | VERONICA_EXTRA_SKILLS_DIR',
    summary: {
      en: 'Export canonical OpenAPI 3.1.0 contracts via CLI for codegen/CI, load SHA-256-admitted Python modules via VERONICA_EXTRA_MODULES_DIR, and pin external declarative skill catalogs via VERONICA_EXTRA_SKILLS_DIR + VERONICA_EXTRA_SKILLS_CATALOG_DIGEST.',
      'zh-CN':
        '通过 CLI 导出标准 OpenAPI 3.1.0 契约用于代码生成与 CI 校验；通过 VERONICA_EXTRA_MODULES_DIR 加载 SHA-256 准入的受治理模块，并通过 VERONICA_EXTRA_SKILLS_DIR + VERONICA_EXTRA_SKILLS_CATALOG_DIGEST 挂载摘要钉扎的外部技能目录。',
    },
    snippet: [
      'python3 -B -m veronica.cli export-openapi --out openapi.json',
      'export VERONICA_EXTRA_MODULES_DIR="./extensions/modules"',
      'export VERONICA_EXTRA_SKILLS_DIR="./extensions/skills"',
      'export VERONICA_EXTRA_SKILLS_CATALOG_DIGEST="<64-hex-sha256>"',
    ].join('\n'),
  },
]);

const HTTP_METHOD_KEYS = new Set([
  'get',
  'put',
  'post',
  'delete',
  'options',
  'head',
  'patch',
  'trace',
]);

const COMPONENT_REF_RE = /^#\/components\/([A-Za-z0-9_-]+)\/([^/]+)(?:\/.*)?$/;

function isPlainRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function decodeJsonPointerSegment(segment: string): string {
  return segment.replace(/~1/g, '/').replace(/~0/g, '~');
}

function isPlatformPath(pathKey: string): boolean {
  return pathKey === '/v1/platform' || pathKey.startsWith('/v1/platform/');
}

function operationTags(operation: Record<string, unknown>): string[] {
  if (!Array.isArray(operation.tags)) return [];
  return operation.tags.filter((t): t is string => typeof t === 'string');
}

function isPlatformTaggedOperation(operation: Record<string, unknown>): boolean {
  return operationTags(operation).some((tag) => tag.trim().toLowerCase() === 'platform');
}

function collectComponentRefs(
  node: unknown,
  out: Array<{ section: string; name: string }>,
  visitedObjects: WeakSet<object>,
): void {
  if (typeof node !== 'object' || node === null) return;
  if (visitedObjects.has(node)) return;
  visitedObjects.add(node);

  if (Array.isArray(node)) {
    for (const item of node) {
      collectComponentRefs(item, out, visitedObjects);
    }
    return;
  }

  for (const [key, val] of Object.entries(node)) {
    if (key === '$ref' && typeof val === 'string') {
      const match = COMPONENT_REF_RE.exec(val);
      if (match) {
        out.push({
          section: match[1],
          name: decodeJsonPointerSegment(match[2]),
        });
      }
      continue;
    }
    collectComponentRefs(val, out, visitedObjects);
  }
}

function collectSecuritySchemeNames(securityList: unknown, out: Set<string>): void {
  if (!Array.isArray(securityList)) return;
  for (const item of securityList) {
    if (!isPlainRecord(item)) continue;
    for (const schemeName of Object.keys(item)) {
      out.add(schemeName);
    }
  }
}

/**
 * Pure, non-mutating OpenAPI 3.1.0 scope filter.
 *
 * - `scope === 'platform'`: returns a full deep clone of `rawSchema`.
 * - `scope === 'tenant'`: fail-closed strips all `/v1/platform/*` paths, platform-only tags
 *   (`platform`), unreferenced platform-only component schemas (using cycle-safe transitive
 *   `$ref` reachability), and unreferenced platform parameters/securitySchemes so tenants
 *   never observe internal platform operator routes or payloads.
 */
export function filterOpenApiSchemaByScope(
  rawSchema: unknown,
  scope: OpenApiScope,
): Record<string, unknown> {
  if (!isPlainRecord(rawSchema)) {
    return {};
  }

  const cloned = structuredClone(rawSchema);
  if (scope === 'platform') {
    return cloned;
  }

  const rawPaths = isPlainRecord(cloned.paths) ? cloned.paths : {};
  const filteredPaths: Record<string, unknown> = {};
  const usedTags = new Set<string>();
  const strippedTags = new Set<string>();
  const referencedSecuritySchemes = new Set<string>();
  let anyKeptOpInheritsTopLevelSecurity = false;

  for (const [pathKey, rawPathItem] of Object.entries(rawPaths)) {
    if (isPlatformPath(pathKey)) {
      if (isPlainRecord(rawPathItem)) {
        for (const [k, v] of Object.entries(rawPathItem)) {
          if (HTTP_METHOD_KEYS.has(k.toLowerCase()) && isPlainRecord(v)) {
            for (const tag of operationTags(v)) strippedTags.add(tag);
          }
        }
      }
      continue;
    }

    if (!isPlainRecord(rawPathItem)) {
      continue;
    }

    let originalMethodCount = 0;
    let keptMethodCount = 0;
    const nextPathItem: Record<string, unknown> = {};

    for (const [itemKey, itemVal] of Object.entries(rawPathItem)) {
      const lowerKey = itemKey.toLowerCase();
      if (HTTP_METHOD_KEYS.has(lowerKey) && isPlainRecord(itemVal)) {
        originalMethodCount += 1;
        if (isPlatformTaggedOperation(itemVal)) {
          for (const tag of operationTags(itemVal)) strippedTags.add(tag);
          continue;
        }
        keptMethodCount += 1;
        nextPathItem[itemKey] = itemVal;
        for (const tag of operationTags(itemVal)) usedTags.add(tag);
        if (Array.isArray(itemVal.security)) {
          collectSecuritySchemeNames(itemVal.security, referencedSecuritySchemes);
        } else {
          anyKeptOpInheritsTopLevelSecurity = true;
        }
      } else {
        nextPathItem[itemKey] = itemVal;
      }
    }

    if (originalMethodCount === 0 || keptMethodCount > 0) {
      filteredPaths[pathKey] = nextPathItem;
    }
  }

  cloned.paths = filteredPaths;

  // Strip platform-only top-level tags if present
  if (Array.isArray(cloned.tags)) {
    cloned.tags = cloned.tags.filter((tagEntry) => {
      if (!isPlainRecord(tagEntry) || typeof tagEntry.name !== 'string') return true;
      const name = tagEntry.name;
      if (name.trim().toLowerCase() === 'platform') return false;
      if (strippedTags.has(name) && !usedTags.has(name)) return false;
      return true;
    });
  }

  if (anyKeptOpInheritsTopLevelSecurity) {
    collectSecuritySchemeNames(cloned.security, referencedSecuritySchemes);
  }

  // Transitive cycle-safe reachability across all `#/components/<section>/<name>` references
  if (isPlainRecord(cloned.components)) {
    const rawComponents = cloned.components;
    const reachableBySection = new Map<string, Set<string>>();
    const worklist: Array<{ section: string; name: string }> = [];
    const seenWalkObjects = new WeakSet<object>();

    collectComponentRefs(filteredPaths, worklist, seenWalkObjects);
    if (isPlainRecord(cloned.webhooks)) {
      collectComponentRefs(cloned.webhooks, worklist, seenWalkObjects);
    }

    while (worklist.length > 0) {
      const nextRef = worklist.pop()!;
      let sectionSet = reachableBySection.get(nextRef.section);
      if (!sectionSet) {
        sectionSet = new Set<string>();
        reachableBySection.set(nextRef.section, sectionSet);
      }
      if (sectionSet.has(nextRef.name)) continue;
      sectionSet.add(nextRef.name);

      const sectionBucket = rawComponents[nextRef.section];
      if (isPlainRecord(sectionBucket) && Object.prototype.hasOwnProperty.call(sectionBucket, nextRef.name)) {
        collectComponentRefs(sectionBucket[nextRef.name], worklist, new WeakSet<object>());
      }
    }

    const nextComponents: Record<string, unknown> = {};
    for (const [sectionName, sectionValue] of Object.entries(rawComponents)) {
      if (!isPlainRecord(sectionValue)) {
        nextComponents[sectionName] = sectionValue;
        continue;
      }

      if (sectionName === 'schemas') {
        const reachableSchemas = reachableBySection.get('schemas') ?? new Set<string>();
        const filteredSchemas: Record<string, unknown> = {};
        for (const [schemaName, schemaDef] of Object.entries(sectionValue)) {
          if (reachableSchemas.has(schemaName)) {
            filteredSchemas[schemaName] = schemaDef;
          }
        }
        nextComponents.schemas = filteredSchemas;
        continue;
      }

      if (sectionName === 'securitySchemes') {
        const filteredSchemes: Record<string, unknown> = {};
        const useReferencedOnly = referencedSecuritySchemes.size > 0;
        for (const [schemeName, schemeDef] of Object.entries(sectionValue)) {
          if (useReferencedOnly) {
            if (referencedSecuritySchemes.has(schemeName)) {
              filteredSchemes[schemeName] = schemeDef;
            }
          } else if (!/^platform/i.test(schemeName)) {
            filteredSchemes[schemeName] = schemeDef;
          }
        }
        nextComponents.securitySchemes = filteredSchemes;
        continue;
      }

      if (sectionName === 'parameters') {
        const reachableParams = reachableBySection.get('parameters') ?? new Set<string>();
        const useReachableOnly = reachableParams.size > 0;
        const filteredParams: Record<string, unknown> = {};
        for (const [paramName, paramDef] of Object.entries(sectionValue)) {
          if (useReachableOnly) {
            if (reachableParams.has(paramName)) {
              filteredParams[paramName] = paramDef;
            }
          } else if (!/^platform/i.test(paramName)) {
            filteredParams[paramName] = paramDef;
          }
        }
        nextComponents.parameters = filteredParams;
        continue;
      }

      const reachableBucket = reachableBySection.get(sectionName);
      if (reachableBucket && reachableBucket.size > 0) {
        const filteredBucket: Record<string, unknown> = {};
        for (const [entryName, entryDef] of Object.entries(sectionValue)) {
          if (reachableBucket.has(entryName)) {
            filteredBucket[entryName] = entryDef;
          }
        }
        nextComponents[sectionName] = filteredBucket;
      } else {
        const filteredBucket: Record<string, unknown> = {};
        for (const [entryName, entryDef] of Object.entries(sectionValue)) {
          if (!/^platform/i.test(entryName)) {
            filteredBucket[entryName] = entryDef;
          }
        }
        nextComponents[sectionName] = filteredBucket;
      }
    }

    cloned.components = nextComponents;
  }

  return cloned;
}
