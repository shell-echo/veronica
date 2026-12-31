import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const webRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const panelPath = path.join(webRoot, 'components/shared/ApiReferencePanel.tsx');

const RUNTIME_IMPORT_SPECIFIER_RE =
  /(?:^|[\s;])(?:import|export)\s+(?!type\b)(?:[\s\S]*?\s+from\s+)?['"]([^'"]+)['"]|import\(\s*['"]([^'"]+)['"]\s*\)/g;
const RESOLVE_SUFFIXES = ['', '.ts', '.tsx', '.mts', '.mjs', '.js', '.jsx', '/index.ts', '/index.tsx', '/index.js'];

function resolveLocalImport(fromFile: string, specifier: string): string | null {
  let base: string | null = null;
  if (specifier.startsWith('@/')) {
    base = path.resolve(webRoot, specifier.slice(2));
  } else if (specifier.startsWith('./') || specifier.startsWith('../')) {
    base = path.resolve(path.dirname(fromFile), specifier);
  }
  if (!base) return null;
  for (const suffix of RESOLVE_SUFFIXES) {
    const candidate = suffix ? `${base}${suffix}` : base;
    try {
      if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) {
        return candidate;
      }
    } catch {
      // continue
    }
  }
  return null;
}

function walkImportGraph(entryFile: string): {
  localFiles: Set<string>;
  externalSpecifiers: Set<string>;
} {
  const localFiles = new Set<string>();
  const externalSpecifiers = new Set<string>();
  const queue: string[] = [path.resolve(entryFile)];

  while (queue.length > 0) {
    const current = queue.pop()!;
    if (localFiles.has(current)) continue;
    localFiles.add(current);
    const src = fs.readFileSync(current, 'utf8');
    const stripped = src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
    RUNTIME_IMPORT_SPECIFIER_RE.lastIndex = 0;
    let match: RegExpExecArray | null;
    while ((match = RUNTIME_IMPORT_SPECIFIER_RE.exec(stripped)) !== null) {
      const spec = match[1] ?? match[2];
      if (!spec || spec.endsWith('.css')) continue;
      if (spec.startsWith('.') || spec.startsWith('@/')) {
        const resolved = resolveLocalImport(current, spec);
        if (resolved && !localFiles.has(resolved)) {
          queue.push(resolved);
        }
      } else {
        externalSpecifiers.add(spec);
      }
    }
  }

  return { localFiles, externalSpecifiers };
}

test('ApiReferencePanel.tsx enforces strict architecture, monochrome styling, zero-CDN, and stability invariants', () => {
  const src = fs.readFileSync(panelPath, 'utf8');

  // Zero Next.js 'use client' directive
  assert.equal(/['"]use client['"]/.test(src), false, 'ApiReferencePanel.tsx must not contain use client directive');

  // Zero broad transition-all
  assert.equal(src.includes('transition-all'), false, 'ApiReferencePanel.tsx must not use transition-all');

  // Zero external URLs or CDN references
  assert.equal(
    /https?:\/\/|unpkg\.com|jsdelivr|cdnjs|swagger-ui|redoc|scalar/i.test(src),
    false,
    'ApiReferencePanel.tsx must contain zero external URLs or CDN references',
  );

  // Zero hardcoded hex colors (#RGB / #RRGGBB / #RRGGBBAA)
  assert.equal(
    /#[0-9a-fA-F]{3,8}\b/.test(src),
    false,
    'ApiReferencePanel.tsx must not hardcode neon or chromatic hex colors',
  );

  // Zero neon rainbow Tailwind pills (monochrome neutral + semantic destructive only)
  assert.equal(
    /\b(?:bg|text|border)-(?:pink|purple|violet|indigo|fuchsia|cyan|sky|teal|blue|green|lime|yellow|orange|amber|emerald|rose)-\d{2,3}\b/.test(
      src,
    ),
    false,
    'ApiReferencePanel.tsx must stay pure monochrome neutral without neon rainbow Tailwind color classes',
  );

  // Zero internal blueprint/contract/remediation jargon
  assert.equal(
    /\b(?:BP0[1-9](?:R\d+)?|B0[78]|CT\d{2,3}|Track[- ]?2|CAP-\d{2}|Wave\s*\d+[A-Za-z]?|P[0-2]-\d{2})\b/i.test(src),
    false,
    'ApiReferencePanel.tsx must contain zero internal jargon',
  );

  // Layout stability & download cleanup invariants
  assert.ok(src.includes('min-w-0'), 'ApiReferencePanel.tsx must enforce min-w-0 flex/grid containment');
  assert.ok(src.includes('w-14'), 'ApiReferencePanel.tsx must enforce fixed-width w-14 method badges');
  assert.ok(src.includes('tabular-nums'), 'ApiReferencePanel.tsx must apply tabular-nums to counters');
  assert.ok(src.includes('overflow-x-auto'), 'ApiReferencePanel.tsx must apply overflow-x-auto on code blocks');
  assert.ok(src.includes('URL.revokeObjectURL'), 'ApiReferencePanel.tsx must revoke Blob object URLs after download');
  assert.ok(
    src.includes('veronica-openapi-3.1-'),
    'ApiReferencePanel.tsx must use veronica-openapi-3.1-${effectiveScope}.json download naming',
  );

  // Strict transitive import isolation for tenant-console & control-plane SPAs
  const graph = walkImportGraph(panelPath);
  const relFiles = Array.from(graph.localFiles).map((f) => path.relative(webRoot, f));

  for (const rel of relFiles) {
    assert.equal(rel.includes('WorkspaceClient'), false, `ApiReferencePanel leaked ${rel}`);
    assert.equal(rel === 'studio.config.ts', false, `ApiReferencePanel leaked ${rel}`);
    assert.equal(rel.startsWith('plugins/wechat/'), false, `ApiReferencePanel leaked ${rel}`);
    assert.equal(rel.startsWith('plugins/xiaohongshu/'), false, `ApiReferencePanel leaked ${rel}`);
    assert.equal(rel.startsWith('plugins/packs/'), false, `ApiReferencePanel leaked ${rel}`);
    assert.equal(rel.includes('MonacoCodeView'), false, `ApiReferencePanel leaked ${rel}`);
    assert.equal(rel.includes('AdminConsoleClient'), false, `ApiReferencePanel leaked ${rel}`);
    assert.equal(rel.startsWith('components/admin/'), false, `ApiReferencePanel leaked ${rel}`);
  }
  assert.equal(graph.externalSpecifiers.has('monaco-editor'), false, 'ApiReferencePanel must not depend on monaco-editor');
  for (const ext of graph.externalSpecifiers) {
    assert.equal(ext === 'next' || ext.startsWith('next/'), false, `ApiReferencePanel must not depend on ${ext}`);
  }

  // Honest naming & URL query sync wiring across Tenant Console, Control Plane, and i18n catalogs
  const enSrc = fs.readFileSync(path.join(webRoot, 'lib/i18n/en.ts'), 'utf8');
  const zhSrc = fs.readFileSync(path.join(webRoot, 'lib/i18n/zh-CN.ts'), 'utf8');
  const tenantSrc = fs.readFileSync(path.join(webRoot, 'components/tenant/TenantConsoleClient.tsx'), 'utf8');
  const adminSrc = fs.readFileSync(path.join(webRoot, 'components/admin/AdminConsoleClient.tsx'), 'utf8');

  assert.equal(zhSrc.includes('开发者与 API 文档'), false, 'zh-CN.ts must replace vague 开发者与 API 文档 label');
  assert.equal(zhSrc.includes('Sig v2'), false, 'zh-CN.ts UI labels must not leak versioned Sig v2 jargon');
  assert.equal(enSrc.includes('Sig v2'), false, 'en.ts UI labels must not leak versioned Sig v2 jargon');
  assert.ok(zhSrc.includes("'admin.section.platform': '平台控制平面'"));
  assert.ok(enSrc.includes("'admin.section.platform': 'Platform Plane'"));
  assert.ok(zhSrc.includes("'tenant.tab.apiDocs': '开发文档'"));
  assert.ok(zhSrc.includes("'admin.tab.apiDocs': '开发文档'"));
  assert.ok(zhSrc.includes("'tenant.apiDocs.title': '开发文档'"));
  assert.ok(zhSrc.includes("'admin.apiDocs.title': '开发文档'"));
  assert.ok(zhSrc.includes('工作区前端定制、受治理模块/外部技能扩展、多语言开发指南与租户级 API 参考。'));
  assert.ok(zhSrc.includes('企业级定制开发指南、4-SPA 分源部署、服务端请求签名接入与平台全量 OpenAPI 参考。'));
  const loginGateSrc = fs.readFileSync(path.join(webRoot, 'components/navigation/LoginGate.tsx'), 'utf8');
  assert.equal(loginGateSrc.includes('Sig v2'), false, 'LoginGate UI copy must not leak versioned Sig v2 jargon');

  assert.ok(enSrc.includes("'tenant.tab.apiDocs': 'Developer Docs'"));
  assert.ok(enSrc.includes("'admin.tab.apiDocs': 'Developer Docs'"));
  assert.ok(enSrc.includes("'tenant.apiDocs.title': 'Developer Docs'"));
  assert.ok(enSrc.includes("'admin.apiDocs.title': 'Developer Docs'"));

  assert.ok(tenantSrc.includes("'tenant-api-docs': '/api-docs'"), 'TenantConsoleClient must preserve /api-docs route');
  assert.ok(adminSrc.includes("'platform-api-docs': '/api-docs'"), 'AdminConsoleClient must preserve /api-docs route');
  assert.ok(tenantSrc.includes('urlSearch={location.search}'), 'TenantConsoleClient must pass location.search to ApiReferencePanel');
  assert.ok(adminSrc.includes('urlSearch={location.search}'), 'AdminConsoleClient must pass location.search to ApiReferencePanel');

  const secondaryNavSrc = fs.readFileSync(
    path.join(webRoot, 'components/navigation/SidebarSecondaryNav.tsx'),
    'utf8',
  );
  assert.ok(
    secondaryNavSrc.includes("scope === 'workspace' && canAccessTenantConsole(sessionInfo)"),
    'SidebarSecondaryNav must role-gate Workspace Developer Docs link to tenant/platform admins',
  );
  assert.ok(
    secondaryNavSrc.includes('/api-docs?view=guide') && secondaryNavSrc.includes('prefetchSpaPlane(devDocsHref)'),
    'SidebarSecondaryNav must link to /api-docs?view=guide with hover prefetch',
  );
});

test('ApiReferencePanel helpers (extractOpenApiOperations, resolveSchemaNode, snippets) and SSR render cleanly', async () => {
  const [{ createServer }, reactPluginMod, React, { renderToStaticMarkup }] = await Promise.all([
    import('vite'),
    import('@vitejs/plugin-react'),
    import('react'),
    import('react-dom/server'),
  ]);

  const reactPlugin = reactPluginMod.default;
  const server = await createServer({
    root: webRoot,
    configFile: false,
    logLevel: 'silent',
    plugins: [reactPlugin()],
    resolve: { alias: { '@': webRoot } },
    server: { middlewareMode: true, hmr: false },
    appType: 'custom',
  });

  try {
    const [panelMod, i18nMod] = await Promise.all([
      server.ssrLoadModule('/components/shared/ApiReferencePanel.tsx') as Promise<
        typeof import('../components/shared/ApiReferencePanel.tsx')
      >,
      server.ssrLoadModule('/lib/i18n/I18nProvider.tsx') as Promise<
        typeof import('../lib/i18n/I18nProvider.tsx')
      >,
    ]);

    const {
      ApiReferencePanel,
      GUIDE_CHAPTER_ORDER,
      OPENAPI_CLI_EXPORT_CMD,
      MAX_SCHEMA_RESOLVE_DEPTH,
      normalizeApiReferenceSubView,
      resolveApiReferenceSubViewFromSearch,
      resolveGuideChapterFromSearch,
      buildUpdatedUrlSearch,
      extractOpenApiOperations,
      resolveSchemaNode,
      buildEndpointCurlSnippet,
      buildBffFetchSnippet,
      buildOpenApiDownloadFilename,
    } = panelMod;
    const { I18nProvider } = i18nMod;

    // 0. URL query sync & view/chapter normalization helpers
    assert.deepEqual(GUIDE_CHAPTER_ORDER, ['workspace', 'sdk', 'backend-ext', 'protocol-deploy']);
    assert.equal(normalizeApiReferenceSubView('backend'), 'backend');
    assert.equal(normalizeApiReferenceSubView('bff'), 'bff');
    assert.equal(normalizeApiReferenceSubView('guide'), 'guide');
    assert.equal(normalizeApiReferenceSubView('sdk'), 'guide');
    assert.equal(normalizeApiReferenceSubView('unknown', 'bff'), 'bff');

    assert.equal(resolveApiReferenceSubViewFromSearch('?view=guide'), 'guide');
    assert.equal(resolveApiReferenceSubViewFromSearch('?view=bff'), 'bff');
    assert.equal(resolveApiReferenceSubViewFromSearch('?view=backend'), 'backend');
    assert.equal(resolveApiReferenceSubViewFromSearch('?foo=1&view=guide&chapter=sdk'), 'guide');
    assert.equal(resolveApiReferenceSubViewFromSearch('?view=sdk'), 'guide');
    assert.equal(resolveApiReferenceSubViewFromSearch('?view=bogus', 'backend'), 'backend');
    assert.equal(resolveApiReferenceSubViewFromSearch('', 'bff'), 'bff');

    assert.equal(resolveGuideChapterFromSearch('?view=guide&chapter=workspace'), 'workspace');
    assert.equal(resolveGuideChapterFromSearch('?view=guide&chapter=sdk'), 'sdk');
    assert.equal(resolveGuideChapterFromSearch('?view=guide&chapter=backend-ext'), 'backend-ext');
    assert.equal(resolveGuideChapterFromSearch('?view=guide&chapter=protocol-deploy'), 'protocol-deploy');
    assert.equal(resolveGuideChapterFromSearch('?view=guide&chapter=all'), 'all');
    assert.equal(resolveGuideChapterFromSearch('?view=guide&chapter=invalid'), 'workspace');

    assert.equal(buildUpdatedUrlSearch('', 'guide', 'sdk'), '?view=guide&chapter=sdk');
    assert.equal(buildUpdatedUrlSearch('?foo=1&view=guide&chapter=sdk', 'bff'), '?foo=1&view=bff');
    assert.equal(buildUpdatedUrlSearch('?foo=1&view=bff', 'backend'), '?foo=1&view=backend');

    // 1. extractOpenApiOperations: handles empty/null gracefully and flattens + resolves parameter $refs
    assert.deepEqual(extractOpenApiOperations(null), []);
    assert.deepEqual(extractOpenApiOperations(undefined), []);
    assert.deepEqual(extractOpenApiOperations({}), []);

    const sampleOpenApi: import('../components/shared/ApiReferencePanel.tsx').OpenApiDocument = {
      openapi: '3.1.0',
      info: {
        title: 'Veronica Multi-Tenant Governed Platform API',
        version: '0.1.0',
      },
      components: {
        parameters: {
          TenantHeader: {
            name: 'X-Veronica-Tenant-Id',
            in: 'header',
            required: true,
            description: 'Target tenant identifier',
            schema: { type: 'string' },
          },
          PrincipalHeader: {
            name: 'X-Veronica-Principal-Id',
            in: 'header',
            required: true,
            schema: { type: 'string' },
          },
          IdempotencyKeyHeader: {
            name: 'X-Veronica-Idempotency-Key',
            in: 'header',
            required: false,
            schema: { type: 'string', minLength: 8, maxLength: 128 },
          },
        },
        schemas: {
          CreateSessionRequest: {
            type: 'object',
            required: ['grant_id'],
            properties: {
              grant_id: { type: 'string', minLength: 4 },
              title: { type: ['string', 'null'], maxLength: 120 },
              metadata: { $ref: '#/components/schemas/SessionMetadata' },
            },
          },
          SessionMetadata: {
            type: 'object',
            properties: {
              tags: { type: 'array', items: { type: 'string' } },
              mode: { type: 'string', enum: ['standard', 'strict'], default: 'standard' },
            },
          },
          SelfCyclicNode: {
            type: 'object',
            properties: {
              id: { type: 'string' },
              next: { $ref: '#/components/schemas/SelfCyclicNode' },
            },
          },
          MutualA: {
            type: 'object',
            properties: {
              b: { $ref: '#/components/schemas/MutualB' },
            },
          },
          MutualB: {
            type: 'object',
            properties: {
              a: { $ref: '#/components/schemas/MutualA' },
            },
          },
          TreeNode: {
            type: 'object',
            properties: {
              label: { type: 'string' },
              children: { type: 'array', items: { $ref: '#/components/schemas/TreeNode' } },
            },
          },
          SharedTimestamp: {
            type: 'object',
            required: ['epoch_ms'],
            properties: {
              epoch_ms: { type: 'integer', minimum: 0 },
            },
          },
          TimeRange: {
            type: 'object',
            properties: {
              start: { $ref: '#/components/schemas/SharedTimestamp' },
              end: { $ref: '#/components/schemas/SharedTimestamp' },
            },
          },
          UnionPayload: {
            oneOf: [
              { $ref: '#/components/schemas/SessionMetadata' },
              { type: 'string' },
            ],
          },
          AnyOfPayload: {
            anyOf: [
              { type: 'integer' },
              { type: 'boolean' },
            ],
          },
          AllOfPayload: {
            allOf: [
              { $ref: '#/components/schemas/SharedTimestamp' },
              { type: 'object', properties: { label: { type: 'string' } } },
            ],
          },
          MapPayload: {
            type: 'object',
            additionalProperties: { $ref: '#/components/schemas/SharedTimestamp' },
          },
          Deep0: { type: 'object', properties: { n: { $ref: '#/components/schemas/Deep1' } } },
          Deep1: { type: 'object', properties: { n: { $ref: '#/components/schemas/Deep2' } } },
          Deep2: { type: 'object', properties: { n: { $ref: '#/components/schemas/Deep3' } } },
          Deep3: { type: 'object', properties: { n: { $ref: '#/components/schemas/Deep4' } } },
          Deep4: { type: 'object', properties: { n: { $ref: '#/components/schemas/Deep5' } } },
          Deep5: { type: 'object', properties: { n: { $ref: '#/components/schemas/Deep6' } } },
          Deep6: { type: 'object', properties: { leaf: { type: 'string' } } },
        },
      },
      paths: {
        '/v1/tenants/{tenant_id}/agent/sessions': {
          parameters: [{ name: 'tenant_id', in: 'path', required: true, schema: { type: 'string' } }],
          post: {
            summary: 'Create an agent session',
            tags: ['agent'],
            security: [{ VeronicaEd25519: [] }, { VeronicaHmacSha256: [] }],
            parameters: [
              { $ref: '#/components/parameters/TenantHeader' },
              { $ref: '#/components/parameters/PrincipalHeader' },
              { $ref: '#/components/parameters/IdempotencyKeyHeader' },
            ],
            requestBody: {
              required: true,
              content: {
                'application/json': {
                  schema: { $ref: '#/components/schemas/CreateSessionRequest' },
                },
              },
            },
            responses: {
              '200': { description: 'Created' },
              '401': { description: 'Unauthorized' },
            },
          },
          get: {
            summary: 'List agent sessions',
            tags: ['agent'],
            security: [{ VeronicaEd25519: [] }],
            parameters: [
              { $ref: '#/components/parameters/TenantHeader' },
              { name: 'limit', in: 'query', required: false, schema: { type: 'integer', maximum: 100 } },
            ],
            responses: { '200': { description: 'Success' } },
          },
        },
        '/v1/tenants/{tenant_id}/agent/sessions/{session_id}/turns/stream': {
          post: {
            summary: 'Stream an agent session turn over SSE',
            tags: ['agent'],
            security: [{ VeronicaEd25519: [] }],
            'x-veronica-streaming': true,
            requestBody: {
              required: true,
              content: {
                'application/json': {
                  schema: {
                    type: 'object',
                    required: ['prompt'],
                    properties: { prompt: { type: 'string' } },
                  },
                },
              },
            },
            responses: { '200': { description: 'SSE event stream' } },
          },
        },
        '/v1/platform/tenants': {
          get: {
            summary: 'List tenants',
            tags: ['platform'],
            security: [{ PlatformVeronicaEd25519: [] }],
            responses: { '200': { description: 'Success' } },
          },
          post: {
            summary: 'Create tenant',
            tags: ['platform'],
            security: [{ PlatformVeronicaEd25519: [] }],
            requestBody: {
              required: true,
              content: {
                'application/json': {
                  schema: {
                    type: 'object',
                    required: ['tenant_id'],
                    properties: { tenant_id: { type: 'string' } },
                  },
                },
              },
            },
            responses: { '201': { description: 'Created' } },
          },
        },
        '/health': {
          get: {
            summary: 'Runtime health',
            tags: ['system'],
            responses: { '200': { description: 'Healthy' } },
          },
        },
        '/metrics': {
          get: {
            summary: 'Operational metrics',
            tags: ['system'],
            responses: { '200': { description: 'Metrics' } },
          },
        },
      },
    };

    const ops = extractOpenApiOperations(sampleOpenApi);
    assert.equal(ops.length, 7);

    // Deterministic path + canonical method ordering (/health, /metrics, /v1/platform/tenants GET then POST, /v1/tenants/... GET then POST, stream POST)
    assert.deepEqual(
      ops.map((o) => `${o.method} ${o.path}`),
      [
        'GET /health',
        'GET /metrics',
        'GET /v1/platform/tenants',
        'POST /v1/platform/tenants',
        'GET /v1/tenants/{tenant_id}/agent/sessions',
        'POST /v1/tenants/{tenant_id}/agent/sessions',
        'POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/turns/stream',
      ],
    );

    const createSessionOp = ops.find((o) => o.id === 'POST /v1/tenants/{tenant_id}/agent/sessions')!;
    assert.equal(createSessionOp.summary, 'Create an agent session');
    assert.deepEqual(createSessionOp.tags, ['agent']);
    // Resolved path + component header params
    const paramNames = createSessionOp.parameters.map((p) => `${p.in}:${p.name}`);
    assert.ok(paramNames.includes('path:tenant_id'));
    assert.ok(paramNames.includes('header:X-Veronica-Tenant-Id'));
    assert.ok(paramNames.includes('header:X-Veronica-Principal-Id'));
    assert.ok(paramNames.includes('header:X-Veronica-Idempotency-Key'));

    // 2. resolveSchemaNode: standard $ref, properties/required, items, oneOf, sibling refs, cyclic refs, and depth cap
    const schemas = sampleOpenApi.components!.schemas!;
    const createSchema = resolveSchemaNode(
      { $ref: '#/components/schemas/CreateSessionRequest' },
      schemas,
    );
    assert.equal(createSchema.refName, 'CreateSessionRequest');
    assert.equal(createSchema.type, 'object');
    assert.equal(createSchema.properties?.length, 3);
    const grantProp = createSchema.properties!.find((p) => p.name === 'grant_id')!;
    assert.equal(grantProp.required, true);
    assert.equal(grantProp.node.type, 'string');
    const titleProp = createSchema.properties!.find((p) => p.name === 'title')!;
    assert.equal(titleProp.required, false);
    assert.equal(titleProp.node.type, 'string | null');
    const metaProp = createSchema.properties!.find((p) => p.name === 'metadata')!;
    assert.equal(metaProp.node.refName, 'SessionMetadata');
    assert.equal(metaProp.node.properties?.find((p) => p.name === 'tags')?.node.items?.type, 'string');

    // Sibling references to the same non-cyclic schema must BOTH resolve cleanly (not falsely flagged cyclic)
    const timeRange = resolveSchemaNode({ $ref: '#/components/schemas/TimeRange' }, schemas);
    const startNode = timeRange.properties!.find((p) => p.name === 'start')!.node;
    const endNode = timeRange.properties!.find((p) => p.name === 'end')!.node;
    assert.equal(startNode.cyclic, undefined);
    assert.equal(endNode.cyclic, undefined);
    assert.equal(startNode.properties?.[0]?.name, 'epoch_ms');
    assert.equal(endNode.properties?.[0]?.name, 'epoch_ms');

    // Direct self-cycle terminates with cyclic: true
    const selfCycle = resolveSchemaNode({ $ref: '#/components/schemas/SelfCyclicNode' }, schemas);
    const nextProp = selfCycle.properties!.find((p) => p.name === 'next')!.node;
    assert.equal(nextProp.cyclic, true);
    assert.equal(nextProp.refName, 'SelfCyclicNode');

    // Mutual cycle A -> B -> A terminates with cyclic: true
    const mutual = resolveSchemaNode({ $ref: '#/components/schemas/MutualA' }, schemas);
    const bNode = mutual.properties!.find((p) => p.name === 'b')!.node;
    const backToA = bNode.properties!.find((p) => p.name === 'a')!.node;
    assert.equal(backToA.cyclic, true);
    assert.equal(backToA.refName, 'MutualA');

    // Array item self-cycle terminates with cyclic: true
    const tree = resolveSchemaNode({ $ref: '#/components/schemas/TreeNode' }, schemas);
    const childrenItems = tree.properties!.find((p) => p.name === 'children')!.node.items!;
    assert.equal(childrenItems.cyclic, true);
    assert.equal(childrenItems.refName, 'TreeNode');

    // Combinator oneOf / anyOf / allOf & additionalProperties resolution
    const union = resolveSchemaNode({ $ref: '#/components/schemas/UnionPayload' }, schemas);
    assert.equal(union.variants?.combinator, 'oneOf');
    assert.equal(union.variants?.nodes.length, 2);

    const anyOfNode = resolveSchemaNode({ $ref: '#/components/schemas/AnyOfPayload' }, schemas);
    assert.equal(anyOfNode.variants?.combinator, 'anyOf');
    assert.equal(anyOfNode.variants?.nodes.length, 2);

    const allOfNode = resolveSchemaNode({ $ref: '#/components/schemas/AllOfPayload' }, schemas);
    assert.equal(allOfNode.variants?.combinator, 'allOf');
    assert.equal(allOfNode.variants?.nodes.length, 2);

    const mapNode = resolveSchemaNode({ $ref: '#/components/schemas/MapPayload' }, schemas);
    assert.ok(mapNode.additionalProperties && typeof mapNode.additionalProperties === 'object');
    assert.equal(mapNode.additionalProperties.refName, 'SharedTimestamp');

    // Depth cap guarantees finite termination on deep non-cyclic chains
    assert.equal(MAX_SCHEMA_RESOLVE_DEPTH, 5);
    const deep = resolveSchemaNode({ $ref: '#/components/schemas/Deep0' }, schemas);
    let cursor = deep;
    let steps = 0;
    while (cursor.properties?.[0]?.node && steps < 20) {
      cursor = cursor.properties[0].node;
      steps += 1;
    }
    assert.ok(steps <= MAX_SCHEMA_RESOLVE_DEPTH, `Expected depth <= ${MAX_SCHEMA_RESOLVE_DEPTH}, got ${steps}`);
    assert.equal(cursor.truncated, true);

    // 3. buildEndpointCurlSnippet & buildBffFetchSnippet
    const tenantCurl = buildEndpointCurlSnippet(createSessionOp, 'tenant', { rootSchemas: schemas });
    assert.ok(tenantCurl.includes('${VERONICA_API_BASE_URL}/v1/tenants/$TENANT_ID/agent/sessions'));
    assert.ok(tenantCurl.includes('X-Veronica-Sig-Version: 2'));
    assert.ok(tenantCurl.includes('X-Veronica-Tenant-Id: $TENANT_ID'));
    assert.ok(tenantCurl.includes('X-Veronica-Principal-Id: $PRINCIPAL_ID'));
    assert.ok(tenantCurl.includes('X-Veronica-Idempotency-Key:'));
    assert.ok(tenantCurl.includes('"grant_id"'));
    assert.equal(/https?:\/\//i.test(tenantCurl), false, 'cURL snippet must not embed hardcoded external URLs');

    const platformPostOp = ops.find((o) => o.id === 'POST /v1/platform/tenants')!;
    const platformCurl = buildEndpointCurlSnippet(platformPostOp, 'platform', { rootSchemas: schemas });
    assert.ok(platformCurl.includes('X-Veronica-Sig-Version: 2'));
    assert.ok(platformCurl.includes('X-Veronica-Principal-Id: $PRINCIPAL_ID'));
    assert.equal(platformCurl.includes('X-Veronica-Tenant-Id'), false);

    const healthOp = ops.find((o) => o.id === 'GET /health')!;
    const healthCurl = buildEndpointCurlSnippet(healthOp, 'tenant');
    assert.ok(healthCurl.includes('${VERONICA_API_BASE_URL}/health'));
    assert.equal(healthCurl.includes('X-Veronica-Signature'), false);

    const tenantBffPost = buildBffFetchSnippet(createSessionOp, 'tenant', { rootSchemas: schemas });
    assert.ok(tenantBffPost.includes("fetch('/api/tenant/agent/sessions'"));
    assert.ok(tenantBffPost.includes("credentials: 'same-origin'"));
    assert.ok(/X-Studio-Csrf-Token/i.test(tenantBffPost));
    assert.equal(tenantBffPost.includes('X-Veronica-Signature'), false);

    const tenantListOp = ops.find((o) => o.id === 'GET /v1/tenants/{tenant_id}/agent/sessions')!;
    const tenantBffGet = buildBffFetchSnippet(tenantListOp, 'tenant');
    assert.ok(tenantBffGet.includes("fetch('/api/tenant/agent/sessions'"));
    assert.equal(/X-Studio-Csrf/i.test(tenantBffGet), false, 'GET BFF fetch should not require CSRF header');

    const platformBffPost = buildBffFetchSnippet(platformPostOp, 'platform', { rootSchemas: schemas });
    assert.ok(platformBffPost.includes("fetch('/api/platform/tenants'"));
    assert.ok(/X-Studio-Csrf-Token/i.test(platformBffPost));

    const streamOp = ops.find(
      (o) => o.id === 'POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/turns/stream',
    )!;
    const streamCurl = buildEndpointCurlSnippet(streamOp, 'tenant');
    assert.ok(streamCurl.includes(' -N '));
    assert.ok(streamCurl.includes('Accept: text/event-stream'));
    const streamBff = buildBffFetchSnippet(streamOp, 'tenant');
    assert.ok(streamBff.includes("fetch('/api/stream/agent/sessions/<session_id>/turns/stream'"));
    assert.ok(streamBff.includes("Accept: 'text/event-stream'"));
    assert.ok(/X-Studio-Csrf-Token/i.test(streamBff));

    const metricsOp = ops.find((o) => o.id === 'GET /metrics')!;
    const metricsBff = buildBffFetchSnippet(metricsOp, 'tenant');
    assert.ok(metricsBff.includes('not exposed through browser BFF proxy'));

    assert.equal(buildOpenApiDownloadFilename('tenant'), 'veronica-openapi-3.1-tenant.json');
    assert.equal(buildOpenApiDownloadFilename('platform'), 'veronica-openapi-3.1-platform.json');
    assert.equal(OPENAPI_CLI_EXPORT_CMD, 'python3 -B -m veronica.cli export-openapi --out openapi.json');

    // 4. SSR Rendering of ApiReferencePanel (skeleton, tenant/platform backend, BFF routes & SSE, SDK surfaces)
    const assertCleanRenderedHtml = (html: string, label: string) => {
      const withoutXmlns = html.replace(/xmlns="http:\/\/www\.w3\.org\/2000\/svg"/g, '');
      assert.equal(
        /https?:\/\/|javascript:|<script/i.test(withoutXmlns),
        false,
        `${label} must emit zero external URLs or scripts`,
      );
      assert.equal(
        /#[0-9a-fA-F]{3,8}\b/.test(withoutXmlns),
        false,
        `${label} must emit zero hardcoded hex colors`,
      );
    };

    const renderPanel = (
      defaultLocale: 'en' | 'zh-CN',
      props: import('../components/shared/ApiReferencePanel.tsx').ApiReferencePanelProps,
    ) =>
      renderToStaticMarkup(
        React.createElement(I18nProvider, {
          defaultLocale,
          children: React.createElement(ApiReferencePanel, props),
        }),
      );

    // 4a. Default cold render opens Customization Guide first without blocking on skeleton
    const defaultColdHtml = renderPanel('zh-CN', { scope: 'tenant' });
    assert.ok(defaultColdHtml.includes('data-testid="api-ref-panel-guide"'));
    assert.equal(defaultColdHtml.includes('data-testid="api-ref-skeleton"'), false);
    const guideTabPos = defaultColdHtml.indexOf('data-testid="api-ref-tab-guide"');
    const backendTabPos = defaultColdHtml.indexOf('data-testid="api-ref-tab-backend"');
    const bffTabPos = defaultColdHtml.indexOf('data-testid="api-ref-tab-bff"');
    assert.ok(guideTabPos >= 0 && backendTabPos > guideTabPos && bffTabPos > backendTabPos,
      'Customization Guide tab must appear first, followed by Backend OpenAPI and BFF Routes');
    assertCleanRenderedHtml(defaultColdHtml, 'ApiReferencePanel(default cold guide)');

    // 4a-2. Backend sub-view without initialData renders loading skeleton
    const skeletonHtml = renderPanel('zh-CN', { scope: 'tenant', urlSearch: '?view=backend' });
    assert.ok(skeletonHtml.includes('data-testid="api-ref-skeleton"'));
    assertCleanRenderedHtml(skeletonHtml, 'ApiReferencePanel(skeleton)');

    const samplePayload: import('../components/shared/ApiReferencePanel.tsx').DevOpenApiResponse = {
      effective_scope: 'tenant',
      platform_api_enabled: false,
      connector_channel_enabled: false,
      backend_openapi: sampleOpenApi,
      bff_routes: [
        {
          methods: ['GET', 'POST'],
          path: '/api/tenant/[[...path]]',
          group: 'tenant-proxy',
          authTier: 'session+csrf',
          enabled: true,
          summary: { en: 'Tenant runtime proxy', 'zh-CN': '租户运行时代理' },
          upstreamMapping: '/v1/tenants/{tenant_id}/*',
        },
        {
          methods: ['GET', 'POST'],
          path: '/api/platform/[[...path]]',
          group: 'platform-proxy',
          authTier: 'platform-admin',
          enabled: false,
          summary: { en: 'Platform control plane proxy', 'zh-CN': '平台控制平面代理' },
          upstreamMapping: '/v1/platform/*',
        },
      ],
      sse_events: [
        {
          event: 'delta',
          summary: { en: 'Incremental assistant token delta', 'zh-CN': '助手增量文本片段' },
        },
        {
          event: 'done',
          summary: { en: 'Turn completion envelope', 'zh-CN': '回合完成事件' },
        },
      ],
    };

    // 4b. Tenant scope backend view (zh-CN)
    const tenantZhHtml = renderPanel('zh-CN', {
      scope: 'tenant',
      initialData: samplePayload,
      initialSubView: 'backend',
    });
    assert.ok(tenantZhHtml.includes('开发文档'));
    assert.ok(tenantZhHtml.includes('OpenAPI 3.1.0'));
    assert.ok(tenantZhHtml.includes('租户视角'));
    assert.ok(tenantZhHtml.includes('定制开发指南'));
    assert.ok(tenantZhHtml.includes('下载 OpenAPI JSON'));
    assert.ok(tenantZhHtml.includes('复制 CLI 导出命令'));
    assert.ok(tenantZhHtml.includes('/v1/tenants/'));
    assert.ok(tenantZhHtml.includes('w-14'));
    assert.ok(tenantZhHtml.includes('tabular-nums'));
    assertCleanRenderedHtml(tenantZhHtml, 'ApiReferencePanel(tenant, zh-CN)');

    // 4c. Platform scope backend view (en)
    const platformEnHtml = renderPanel('en', {
      scope: 'platform',
      initialData: { ...samplePayload, effective_scope: 'platform', platform_api_enabled: true },
    });
    assert.ok(platformEnHtml.includes('Developer Docs'));
    assert.ok(platformEnHtml.includes('Platform Full Scope'));
    assert.ok(platformEnHtml.includes('Customization Guide'));
    assert.ok(platformEnHtml.includes('Download OpenAPI JSON'));
    assertCleanRenderedHtml(platformEnHtml, 'ApiReferencePanel(platform, en)');

    // 4d. BFF routes & SSE view via ?view=bff URL query sync
    const bffHtml = renderPanel('zh-CN', {
      scope: 'tenant',
      initialData: samplePayload,
      urlSearch: '?view=bff',
    });
    assert.ok(bffHtml.includes('data-testid="api-ref-panel-bff"'));
    assert.ok(bffHtml.includes('BFF_ENABLE_PLATFORM_API=0'));
    assert.ok(bffHtml.includes('BFF_ENABLE_CONNECTOR_CHANNEL=0'));
    assert.ok(bffHtml.includes('/api/tenant/[[...path]]'));
    assert.ok(bffHtml.includes('/api/platform/[[...path]]'));
    assert.ok(bffHtml.includes('delta'));
    assert.ok(bffHtml.includes('助手增量文本片段'));
    assertCleanRenderedHtml(bffHtml, 'ApiReferencePanel(bff)');

    // 4e. Customization Guide — all 4 chapters in BOTH zh-CN and en via ?view=guide&chapter=<id> and all
    for (const loc of ['zh-CN', 'en'] as const) {
      const ch1Html = renderPanel(loc, {
        scope: 'tenant',
        initialData: samplePayload,
        urlSearch: '?view=guide&chapter=workspace',
      });
      assert.ok(ch1Html.includes('data-testid="api-ref-panel-guide"'));
      assert.ok(ch1Html.includes('data-testid="guide-section-workspace"'));
      assert.ok(ch1Html.includes('apps/web/extensions/index.ts'));
      assert.ok(ch1Html.includes('apps/web/extensions/policy.ts'));
      assert.ok(ch1Html.includes('defineStudioExtension'));
      assert.ok(ch1Html.includes('disabledStarterSkillIds'));
      assert.ok(ch1Html.includes('fullscreen-studio'));
      assert.ok(ch1Html.includes('StudioPluginHost'));
      assert.ok(ch1Html.includes('LocalizedText'));
      assert.ok(ch1Html.includes('My Tool'));
      assert.ok(ch1Html.includes('i18nOverrides'));
      assert.ok(ch1Html.includes('catalog.module.'));
      assert.ok(ch1Html.includes('LocalQrHandoffModal'));
      assertCleanRenderedHtml(ch1Html, `ApiReferencePanel(guide:workspace,${loc})`);

      const ch2Html = renderPanel(loc, {
        scope: 'tenant',
        initialData: samplePayload,
        urlSearch: '?view=guide&chapter=sdk',
      });
      assert.ok(ch2Html.includes('data-testid="guide-section-sdk"'));
      assert.ok(ch2Html.includes('apps/web/templates/minimal-app/'));
      assert.ok(ch2Html.includes('apps/web/sdk/index.ts'));
      assert.ok(ch2Html.includes('parseOfficialPluginPackSelection'));
      assert.ok(ch2Html.includes('resolveAuthorizedStudioCapabilities'));
      assert.ok(ch2Html.includes('resolveCatalogEntryDisplay'));
      assert.ok(ch2Html.includes('apiJson'));
      assert.ok(ch2Html.includes('fetchRuntimeConfig'));
      assert.ok(ch2Html.includes('StructuredStreamParser'));
      assert.ok(ch2Html.includes('reduceStructuredDocumentSnapshots'));
      assertCleanRenderedHtml(ch2Html, `ApiReferencePanel(guide:sdk,${loc})`);

      const ch3Html = renderPanel(loc, {
        scope: 'tenant',
        initialData: samplePayload,
        urlSearch: '?view=guide&chapter=backend-ext',
      });
      assert.ok(ch3Html.includes('data-testid="guide-section-backend-ext"'));
      assert.ok(ch3Html.includes('VERONICA_EXTRA_MODULES_DIR'));
      assert.ok(ch3Html.includes('manifest.json'));
      assert.ok(ch3Html.includes('display_name_i18n'));
      assert.ok(ch3Html.includes('description_i18n'));
      assert.ok(ch3Html.includes('VERONICA_EXTRA_SKILLS_DIR'));
      assert.ok(ch3Html.includes('SKILL.md'));
      assert.ok(ch3Html.includes('VERONICA_EXTRA_SKILLS_CATALOG_DIGEST'));
      assert.ok(ch3Html.includes('/tenant/modules'));
      assert.ok(ch3Html.includes(OPENAPI_CLI_EXPORT_CMD));
      assertCleanRenderedHtml(ch3Html, `ApiReferencePanel(guide:backend-ext,${loc})`);

      const ch4Html = renderPanel(loc, {
        scope: 'platform',
        initialData: { ...samplePayload, effective_scope: 'platform', platform_api_enabled: true },
        urlSearch: '?view=guide&chapter=protocol-deploy',
      });
      assert.ok(ch4Html.includes('data-testid="guide-section-protocol-deploy"'));
      assert.ok(ch4Html.includes('/openai/v1/chat/completions'));
      assert.ok(ch4Html.includes('/openai/v1/responses'));
      assert.ok(ch4Html.includes('/openai/v1/models'));
      assert.ok(ch4Html.includes('X-Veronica-Sig-Version: 2'));
      assert.ok(ch4Html.includes('X-Veronica-Signed-Headers'));
      assert.ok(ch4Html.includes('spa/studio'));
      assert.ok(ch4Html.includes('spa/tenant-console'));
      assert.ok(ch4Html.includes('spa/control-plane'));
      assert.ok(ch4Html.includes('spa/public-surfaces'));
      assert.ok(ch4Html.includes('BFF_ENABLE_PLATFORM_API=0'));
      assert.ok(ch4Html.includes('docs/WEB_DEVELOPER_GUIDE.zh-CN.md'));
      assert.ok(ch4Html.includes('docs/EXTENSION_SDK_GUIDE.zh-CN.md'));
      assert.ok(ch4Html.includes('docs/PLATFORM_EXTENSION_FOUNDATION.zh-CN.md'));
      assert.ok(ch4Html.includes('docs/BUSINESS_DEVELOPMENT_GUIDE.md'));
      assert.ok(ch4Html.includes('docs/BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md'));
      assertCleanRenderedHtml(ch4Html, `ApiReferencePanel(guide:protocol-deploy,${loc})`);

      // Expand-all chapter view renders all 4 chapter sections together cleanly
      const allChaptersHtml = renderPanel(loc, {
        scope: 'tenant',
        initialData: samplePayload,
        urlSearch: '?view=guide&chapter=all',
      });
      assert.ok(allChaptersHtml.includes('data-testid="guide-section-workspace"'));
      assert.ok(allChaptersHtml.includes('data-testid="guide-section-sdk"'));
      assert.ok(allChaptersHtml.includes('data-testid="guide-section-backend-ext"'));
      assert.ok(allChaptersHtml.includes('data-testid="guide-section-protocol-deploy"'));
      assertCleanRenderedHtml(allChaptersHtml, `ApiReferencePanel(guide:all,${loc})`);
    }

    // Legacy initialSubView: 'sdk' alias continues to render Customization Guide cleanly
    const legacySdkAliasHtml = renderPanel('en', {
      scope: 'tenant',
      initialData: samplePayload,
      initialSubView: 'sdk',
    });
    assert.ok(legacySdkAliasHtml.includes('data-testid="api-ref-panel-guide"'));
    assertCleanRenderedHtml(legacySdkAliasHtml, 'ApiReferencePanel(legacy sdk alias)');

    // 4f. Resilience to partial/empty API payload across all sub-views
    const emptyPayload: import('../components/shared/ApiReferencePanel.tsx').DevOpenApiResponse = {};
    for (const subView of ['backend', 'bff', 'guide'] as const) {
      const html = renderPanel('zh-CN', {
        scope: 'tenant',
        initialData: emptyPayload,
        initialSubView: subView,
      });
      assert.ok(html.includes('data-testid="api-reference-panel"'));
      assertCleanRenderedHtml(html, `ApiReferencePanel(empty,${subView})`);
    }
  } finally {
    await server.close();
  }
});
