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
      OPENAPI_CLI_EXPORT_CMD,
      MAX_SCHEMA_RESOLVE_DEPTH,
      extractOpenApiOperations,
      resolveSchemaNode,
      buildEndpointCurlSnippet,
      buildBffFetchSnippet,
      buildOpenApiDownloadFilename,
    } = panelMod;
    const { I18nProvider } = i18nMod;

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

    // 4a. Loading skeleton (no initialData)
    const skeletonHtml = renderPanel('zh-CN', { scope: 'tenant' });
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
    const tenantZhHtml = renderPanel('zh-CN', { scope: 'tenant', initialData: samplePayload });
    assert.ok(tenantZhHtml.includes('开发者与 API 参考'));
    assert.ok(tenantZhHtml.includes('OpenAPI 3.1.0'));
    assert.ok(tenantZhHtml.includes('租户视角'));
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
    assert.ok(platformEnHtml.includes('Developer &amp; API Reference'));
    assert.ok(platformEnHtml.includes('Platform Full Scope'));
    assert.ok(platformEnHtml.includes('Download OpenAPI JSON'));
    assertCleanRenderedHtml(platformEnHtml, 'ApiReferencePanel(platform, en)');

    // 4d. BFF routes & SSE view
    const bffHtml = renderPanel('zh-CN', {
      scope: 'tenant',
      initialData: samplePayload,
      initialSubView: 'bff',
    });
    assert.ok(bffHtml.includes('BFF_ENABLE_PLATFORM_API=0'));
    assert.ok(bffHtml.includes('BFF_ENABLE_CONNECTOR_CHANNEL=0'));
    assert.ok(bffHtml.includes('/api/tenant/[[...path]]'));
    assert.ok(bffHtml.includes('/api/platform/[[...path]]'));
    assert.ok(bffHtml.includes('delta'));
    assert.ok(bffHtml.includes('助手增量文本片段'));
    assertCleanRenderedHtml(bffHtml, 'ApiReferencePanel(bff)');

    // 4e. SDK & Customization view (exercises built-in fallback developer_surfaces)
    const sdkHtml = renderPanel('en', {
      scope: 'tenant',
      initialData: samplePayload,
      initialSubView: 'sdk',
    });
    assert.ok(sdkHtml.includes('apps/web/extensions/index.ts'));
    assert.ok(sdkHtml.includes('apps/web/sdk/index.ts'));
    assert.ok(sdkHtml.includes('apps/web/templates/minimal-app/'));
    assert.ok(sdkHtml.includes(OPENAPI_CLI_EXPORT_CMD));
    assertCleanRenderedHtml(sdkHtml, 'ApiReferencePanel(sdk)');

    // 4f. Resilience to partial/empty API payload across all sub-views
    const emptyPayload: import('../components/shared/ApiReferencePanel.tsx').DevOpenApiResponse = {};
    for (const subView of ['backend', 'bff', 'sdk'] as const) {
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
