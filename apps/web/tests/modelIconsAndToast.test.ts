import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

import {
  AUTO_ROUTE_MODEL_ID,
  BUILTIN_MODEL_ICON_KEYS,
  BUILTIN_MODEL_ICON_PRESETS,
  inferModelIconFromId,
  inferModelIconPreset,
  resolveCatalogModelMeta,
  resolveEffectiveModelIcon,
  resolveModelRoleBadge,
  validateModelIconValue,
} from '../lib/workspace/modelIcons.ts';

const webRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const repoRoot = path.resolve(webRoot, '..', '..');

test('BUILTIN_MODEL_ICON_KEYS stays 100% synchronized with Python control_plane_contract.py', () => {
  const pySrc = fs.readFileSync(
    path.join(repoRoot, 'src/veronica/adapters/control_plane_contract.py'),
    'utf8',
  );
  const match = /BUILTIN_MODEL_ICON_KEYS:\s*Tuple\[str,\s*\.\.\.\]\s*=\s*\(([\s\S]*?)\)/.exec(pySrc);
  assert.ok(match, 'BUILTIN_MODEL_ICON_KEYS block must exist in control_plane_contract.py');
  const pyKeys = Array.from(match[1].matchAll(/'([^']+)'/g), (m) => m[1]);
  assert.deepEqual([...BUILTIN_MODEL_ICON_KEYS], pyKeys);

  // Every preset key also has a label definition in BUILTIN_MODEL_ICON_PRESETS
  const presetKeys = BUILTIN_MODEL_ICON_PRESETS.map((p) => p.key);
  assert.deepEqual(presetKeys, [...BUILTIN_MODEL_ICON_KEYS]);
});

test('validateModelIconValue enforces fail-closed presets and safe HTTPS/same-origin raster URLs', () => {
  assert.deepEqual(validateModelIconValue(null), { valid: true, normalized: null, kind: 'empty' });
  assert.deepEqual(validateModelIconValue('   '), { valid: true, normalized: null, kind: 'empty' });

  assert.deepEqual(validateModelIconValue('DeepSeek'), {
    valid: true,
    normalized: 'deepseek',
    kind: 'preset',
  });
  assert.deepEqual(validateModelIconValue('deepseek-reasoner'), {
    valid: true,
    normalized: 'deepseek-reasoner',
    kind: 'preset',
  });
  assert.deepEqual(validateModelIconValue('https://cdn.example.com/models/qwen.webp?v=2'), {
    valid: true,
    normalized: 'https://cdn.example.com/models/qwen.webp?v=2',
    kind: 'url',
  });
  assert.deepEqual(validateModelIconValue('/icons/custom-model.png'), {
    valid: true,
    normalized: '/icons/custom-model.png',
    kind: 'url',
  });
  assert.deepEqual(validateModelIconValue('https://[fe8::1]/icon.png'), {
    valid: true,
    normalized: 'https://[fe8::1]/icon.png',
    kind: 'url',
  });
  assert.deepEqual(validateModelIconValue('https://[::ffff:8.8.8.8]/icon.png'), {
    valid: true,
    normalized: 'https://[::ffff:8.8.8.8]/icon.png',
    kind: 'url',
  });

  const rejected = [
    'not-a-preset',
    'javascript:alert(1)',
    'javascript://evil.com/x.png',
    'data:image/png;base64,iVBORw0KGgo=',
    'http://example.com/icon.png',
    'https:example.com/icon.png',
    'file:///etc/passwd.png',
    '//evil.com/icon.png',
    '/../secret.png',
    '/icons/%2e%2e/secret.png',
    '/icons/%2e/secret.png',
    '/icons/%2f/secret.png',
    '/icons/%zz/secret.png',
    'https://example.com/../secret.png',
    'https://example.com/%2e%2e/secret.png',
    'https://example.com/%zz/secret.png',
    'https://example.com/vector.svg',
    '/icons/vector.svg',
    'https://example.com/no-ext',
    'https://user:pass@example.com/icon.png',
    'https://@example.com/icon.png',
    'https://:@example.com/icon.png',
    'https://example.com/icon.png#hash',
    'https://example.com/icon.png#',
    '/icons/icon.png#hash',
    '/icons/icon.png#',
    'https://169.254.169.254/meta.png',
    'https://2852039166/icon.png',
    'https://0xa9.0xfe.0xa9.0xfe/icon.png',
    'https://0251.0376.0251.0376/icon.png',
    'https://169.254.43518/icon.png',
    'https://0.0.0.0/a.png',
    'https://0.1.2.3/a.png',
    'https://224.0.0.1/a.png',
    'https://[fe80::1]/icon.png',
    'https://[ff02::1]/icon.png',
    'https://[::]/icon.png',
    'https://[::ffff:169.254.169.254]/icon.png',
    'https://[::ffff:0.0.0.0]/icon.png',
    'https://[::ffff:0.1.2.3]/icon.png',
    'https://[::ffff:224.0.0.1]/icon.png',
    'https://example.com/a b.png',
    'https://example.com/a\nb.png',
    '/icons\\a.png',
    `https://example.com/${'a'.repeat(505)}.png`,
  ];

  for (const val of rejected) {
    const res = validateModelIconValue(val);
    assert.equal(res.valid, false, `Expected rejection for: ${val}`);
    assert.equal(res.kind, 'invalid');
  }
});

test('resolveEffectiveModelIcon follows strict precedence: offering > provider > smart fallback', () => {
  // 1. Offering icon wins over provider icon and smart fallback
  assert.deepEqual(
    resolveEffectiveModelIcon({
      modelId: 'gpt-4o-mini',
      offeringIcon: 'gemini',
      providerIcon: 'openai',
    }),
    { kind: 'preset', preset: 'gemini', source: 'offering' },
  );

  // 2. Offering custom URL falls back to provider preset when image fails to load
  assert.deepEqual(
    resolveEffectiveModelIcon({
      modelId: 'my-custom-model',
      offeringIcon: 'https://cdn.example.com/custom.png',
      providerIcon: 'qwen',
    }),
    {
      kind: 'url',
      url: 'https://cdn.example.com/custom.png',
      fallbackPreset: 'qwen',
      source: 'offering',
    },
  );

  // 3. Provider icon wins when offering icon is unset
  assert.deepEqual(
    resolveEffectiveModelIcon({
      modelId: 'custom-enterprise-v1',
      offeringIcon: null,
      providerIcon: 'claude',
    }),
    { kind: 'preset', preset: 'claude', source: 'provider' },
  );

  // 4. Invalid offering icon fails closed and falls back cleanly to provider icon
  assert.deepEqual(
    resolveEffectiveModelIcon({
      modelId: 'custom-enterprise-v1',
      offeringIcon: 'javascript:alert(1)',
      providerIcon: 'mistral',
    }),
    { kind: 'preset', preset: 'mistral', source: 'provider' },
  );

  // 5. Smart fallback by modelId and modelRole when neither offering nor provider configures an icon
  assert.deepEqual(
    resolveEffectiveModelIcon({ modelId: AUTO_ROUTE_MODEL_ID }),
    { kind: 'preset', preset: 'auto', source: 'fallback' },
  );
  assert.equal(inferModelIconPreset('deepseek-reasoner'), 'deepseek-reasoner');
  assert.equal(inferModelIconPreset('qwen-2.5-72b'), 'qwen');
  assert.equal(inferModelIconPreset('glm-4-plus'), 'glm');
  assert.equal(inferModelIconPreset('kimi-k2'), 'kimi');
  assert.equal(inferModelIconPreset('custom-model', 'vision_understand'), 'vision');
  assert.equal(inferModelIconPreset('custom-model', 'judge_arbiter'), 'arbiter');
});

test('Expanded official AI brand presets validate cleanly and infer accurately from model/provider IDs', () => {
  const expandedBrands = [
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

  for (const key of expandedBrands) {
    assert.ok(BUILTIN_MODEL_ICON_KEYS.includes(key), `Expected ${key} in BUILTIN_MODEL_ICON_KEYS`);
    const preset = BUILTIN_MODEL_ICON_PRESETS.find((p) => p.key === key);
    assert.ok(preset, `Expected preset definition for ${key}`);
    assert.equal(preset.group, 'brand');
    assert.ok(preset.labelEn.trim().length > 0);
    assert.ok(preset.labelZh.trim().length > 0);
    assert.deepEqual(validateModelIconValue(key), { valid: true, normalized: key, kind: 'preset' });
    assert.deepEqual(validateModelIconValue(key.toUpperCase()), {
      valid: true,
      normalized: key,
      kind: 'preset',
    });
  }

  const inferenceCases: Array<[string, string]> = [
    ['openrouter/auto', 'openrouter'],
    ['openrouter/anthropic/claude-3.5-sonnet', 'openrouter'],
    ['azure-openai-eastus', 'azure'],
    ['azure/gpt-4o', 'azure'],
    ['bedrock/anthropic.claude-3-5-sonnet', 'bedrock'],
    ['amazon.nova-pro-v1:0', 'bedrock'],
    ['amazon.titan-text-express-v1', 'bedrock'],
    ['vertex-ai/gemini-2.5-pro', 'vertex'],
    ['siliconflow/deepseek-ai/DeepSeek-V3', 'siliconflow'],
    ['volcengine/ark-prod', 'volcengine'],
    ['ark-20250101', 'volcengine'],
    ['ep-20250214123456-abcde', 'volcengine'],
    ['doubao-1.5-pro-32k', 'doubao'],
    ['aliyun-bailian', 'aliyun'],
    ['dashscope/qwen-max', 'aliyun'],
    ['huggingface/zephyr-7b', 'huggingface'],
    ['hf:meta-llama/Llama-3.3-70B-Instruct', 'huggingface'],
    ['perplexity/sonar-pro', 'perplexity'],
    ['sonar-reasoning-pro', 'perplexity'],
    ['nvidia/llama-3.1-nemotron-70b-instruct', 'nvidia'],
    ['nemotron-4-340b', 'nvidia'],
    ['hunyuan-turbos-latest', 'hunyuan'],
    ['step-2-16k', 'stepfun'],
    ['stepfun/step-1v-8k', 'stepfun'],
    ['yi-lightning', 'yi'],
    ['01-ai/yi-large', 'yi'],
    ['baichuan4-turbo', 'baichuan'],
    // Existing brands remain accurate
    ['gpt-4o-mini', 'openai'],
    ['o3-mini', 'openai'],
    ['claude-3-7-sonnet', 'claude'],
    ['gemini-2.5-pro', 'gemini'],
    ['llama-3.3-70b', 'llama'],
    ['mistral-large', 'mistral'],
    ['command-r-plus', 'cohere'],
    ['grok-3', 'grok'],
    ['minimax-text-01', 'minimax'],
    ['ollama/qwen2.5', 'ollama'],
    ['vllm-local', 'vllm'],
  ];

  for (const [modelId, expected] of inferenceCases) {
    assert.equal(
      inferModelIconPreset(modelId),
      expected,
      `inferModelIconPreset(${modelId}) should resolve to ${expected}`,
    );
    assert.equal(
      inferModelIconFromId(modelId),
      expected,
      `inferModelIconFromId(${modelId}) should match inferModelIconPreset`,
    );
  }
});

test('ModelPresetSvg renders crisp inline SVGs for all 46 presets with zero external URLs or duplicate defs IDs', async () => {
  const iconSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/ModelIcon.tsx'), 'utf8');
  assert.equal(/https?:\/\//i.test(iconSrc), false, 'ModelIcon.tsx must contain zero external URLs');
  assert.equal(/<script\b/i.test(iconSrc), false, 'ModelIcon.tsx must contain zero <script> tags');
  assert.equal(/\btransition-all\b/.test(iconSrc), false, 'ModelIcon.tsx must not use transition-all');
  assert.equal(
    /#[0-9a-fA-F]{3,8}\b/.test(iconSrc),
    false,
    'ModelIcon.tsx must contain zero hardcoded hex colors',
  );
  assert.equal(
    /\b(?:text|fill|stroke|bg)-(?:red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose|slate|zinc)-/.test(
      iconSrc,
    ),
    false,
    'ModelIcon.tsx must contain zero chromatic or non-neutral Tailwind color classes',
  );
  // Every preset key must be explicitly handled in ModelPresetSvg
  for (const key of BUILTIN_MODEL_ICON_KEYS) {
    assert.ok(
      iconSrc.includes(`case '${key}':`),
      `ModelPresetSvg must declare explicit case '${key}':`,
    );
  }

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
    const mod = (await server.ssrLoadModule('/components/workspace/ModelIcon.tsx')) as {
      ModelPresetSvg: React.ComponentType<{ preset: string; className?: string }>;
    };
    const seenIds = new Set<string>();
    const combinedNodes: React.ReactElement[] = [];
    for (const preset of BUILTIN_MODEL_ICON_KEYS) {
      const singleHtml = renderToStaticMarkup(
        React.createElement(mod.ModelPresetSvg, { preset }),
      );
      assert.match(singleHtml, /^<svg\b[^>]*viewBox="0 0 24 24"/, `${preset} must render viewBox="0 0 24 24" inline SVG`);
      assert.ok(singleHtml.includes('aria-hidden="true"'), `${preset} SVG must be aria-hidden`);
      const scrubbed = singleHtml.replace(/xmlns="http:\/\/www\.w3\.org\/2000\/svg"/g, '');
      assert.equal(/https?:\/\/|data:|javascript:|<script|<image|<foreignObject/i.test(scrubbed), false, `${preset} SVG must not embed external URLs or scripts`);
      assert.equal(/#[0-9a-fA-F]{3,8}\b/.test(singleHtml), false, `${preset} SVG must emit zero hardcoded hex colors`);
      if (preset === 'deepseek' || preset === 'deepseek-reasoner' || preset === 'huggingface') {
        assert.ok(singleHtml.includes('<mask '), `${preset} SVG must use transparent <mask> cutouts`);
      }

      // Render twice together to ensure zero duplicate SVG <defs> IDs across multiple instances
      combinedNodes.push(
        React.createElement(mod.ModelPresetSvg, { key: `${preset}-a`, preset }),
        React.createElement(mod.ModelPresetSvg, { key: `${preset}-b`, preset }),
      );
    }
    const allHtml = renderToStaticMarkup(React.createElement('div', null, ...combinedNodes));
    for (const m of allHtml.matchAll(/\bid="([^"]+)"/g)) {
      const idVal = m[1];
      assert.equal(seenIds.has(idVal), false, `Duplicate SVG element id detected across rendered icons: ${idVal}`);
      seenIds.add(idVal);
    }
  } finally {
    await server.close();
  }
});

test('resolveCatalogModelMeta resolves offering priority/scope, provider fallback, and role badges', () => {
  const offerings = [
    {
      offering_id: 'off-global',
      provider_id: 'prov-global',
      model_id: 'deepseek-chat',
      display_name: 'DeepSeek Global',
      model_role: 'text_chat',
      priority: 5,
      tenant_scope: null,
      offering_icon: null,
      provider_icon: 'deepseek',
      icon: 'deepseek',
    },
    {
      offering_id: 'off-tenant',
      provider_id: 'prov-tenant',
      model_id: 'deepseek-chat',
      display_name: 'DeepSeek Acme Dedicated',
      model_role: 'text_chat',
      priority: 50,
      tenant_scope: 'acme',
      offering_icon: '/icons/acme-ds.png',
      provider_icon: 'deepseek',
      icon: '/icons/acme-ds.png',
    },
  ];
  const providers = [
    {
      provider_id: 'prov-qwen',
      display_name: 'Qwen Gateway',
      icon: 'qwen',
      models: ['qwen-*'],
      tenant_scope: null,
    },
  ];

  // Tenant-scoped offering beats global offering even with higher numeric priority
  const dsMeta = resolveCatalogModelMeta('deepseek-chat', offerings, providers);
  assert.ok(dsMeta);
  assert.equal(dsMeta.displayName, 'DeepSeek Acme Dedicated');
  assert.equal(dsMeta.offeringIcon, '/icons/acme-ds.png');
  assert.equal(dsMeta.providerIcon, 'deepseek');

  // Legacy model without offering falls back to matching wildcard provider icon
  const qwenMeta = resolveCatalogModelMeta('qwen-max', offerings, providers);
  assert.ok(qwenMeta);
  assert.equal(qwenMeta.providerId, 'prov-qwen');
  assert.equal(qwenMeta.offeringIcon, null);
  assert.equal(qwenMeta.providerIcon, 'qwen');

  // Role badges reflect explicit model_role or smart inference
  assert.equal(resolveModelRoleBadge('custom-x', 'zh-CN', 'vision_understand'), '视觉');
  assert.equal(resolveModelRoleBadge('custom-x', 'en', 'judge_arbiter'), 'Arbiter');
  assert.equal(resolveModelRoleBadge('deepseek-reasoner', 'zh-CN', 'text_chat'), '推理');
});

test('Toast error routing replaces native alert() and transient error <Alert> banners across Studio', () => {
  const walkTsFiles = (dir: string): string[] => {
    const out: string[] = [];
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) out.push(...walkTsFiles(full));
      else if (entry.name.endsWith('.ts') || entry.name.endsWith('.tsx')) out.push(full);
    }
    return out;
  };

  // 1. Zero native window.alert(...) / alert(...) calls in spa or components
  for (const dir of [path.join(webRoot, 'spa'), path.join(webRoot, 'components')]) {
    for (const file of walkTsFiles(dir)) {
      const src = fs.readFileSync(file, 'utf8');
      assert.equal(
        /\b(?:window\.)?alert\(/.test(src),
        false,
        `Found native alert() call in ${path.relative(webRoot, file)}`,
      );
    }
  }

  // 2. Transient error <Alert variant="destructive"> banners removed in favor of Veronica Toast
  const noDestructiveAlertFiles = [
    'components/workspace/SandboxPanel.tsx',
    'components/tenant/TenantConsoleClient.tsx',
    'components/tenant/TenantApplicationsPanel.tsx',
    'components/tenant/TenantSandboxConnectionsPanel.tsx',
    'components/admin/AdminConsoleClient.tsx',
    'components/admin/CapabilityGovernancePanel.tsx',
    'components/admin/PreviewPolicyCard.tsx',
    'components/admin/SandboxInteractionPolicyCard.tsx',
    'components/admin/StorageConnectionsPanel.tsx',
    'components/capabilities/TenantCapabilityEditorDialog.tsx',
    'components/share/TaskShareDialog.tsx',
    'components/navigation/LoginGate.tsx',
  ];
  for (const rel of noDestructiveAlertFiles) {
    const src = fs.readFileSync(path.join(webRoot, rel), 'utf8');
    assert.equal(
      src.includes('<Alert variant="destructive"'),
      false,
      `${rel} must use Veronica toast instead of <Alert variant="destructive">`,
    );
    assert.ok(src.includes('toast.error('), `${rel} must route errors through toast.error(...)`);
  }

  // 3. WorkspaceClient removes transient actionBlocked banner Alert while preserving tombstone notice,
  //    routes errors & human-control retry action (with response status checks) through toast.error,
  //    and wires catalog model icons.
  const wsSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/WorkspaceClient.tsx'), 'utf8');
  assert.equal(wsSrc.includes("t('workspace.actionBlocked')"), false);
  assert.ok(wsSrc.includes("t('workspace.tombstoneTitle')"));
  assert.ok(wsSrc.includes("toast.error(t('workspace.errHumanControlActive')"));
  assert.ok(wsSrc.includes('if (!compRes.ok)'));
  assert.ok(wsSrc.includes('if (!delRes.ok && delRes.status !== 404)'));
  assert.ok(wsSrc.includes('resolveCatalogModelMeta('));
  assert.ok(wsSrc.includes('offeringIcon={meta?.offeringIcon}'));

  // 4. ModelIcon custom <img> enforces no-referrer + onError fallback; ModelIconPicker bounds popover height
  const iconSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/ModelIcon.tsx'), 'utf8');
  assert.ok(iconSrc.includes('referrerPolicy="no-referrer"'));
  assert.ok(iconSrc.includes('onError={() => setFailedUrl(resolved.url)}'));

  const pickerSrc = fs.readFileSync(path.join(webRoot, 'components/admin/ModelIconPicker.tsx'), 'utf8');
  assert.ok(pickerSrc.includes('overflow-y-auto'));
  assert.ok(pickerSrc.includes('collisionPadding'));

  // 5. Preview/file editor transient save/search errors route through toast.error without duplicate inline bars
  const filePaneSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/FilePreviewPane.tsx'), 'utf8');
  assert.equal(filePaneSrc.includes('setSaveError'), false);
  assert.ok(filePaneSrc.includes("toast.error(res.error ?? t('workspace.sandbox.previewSaveFailed'))"));

  const pagedSrc = fs.readFileSync(path.join(webRoot, 'components/preview/PagedDocumentViewer.tsx'), 'utf8');
  assert.equal(pagedSrc.includes('patchSaveError'), false);
  assert.ok(pagedSrc.includes('toast.error(msg)'));

  const draftSrc = fs.readFileSync(path.join(webRoot, 'components/preview/usePreviewDraft.ts'), 'utf8');
  assert.ok(draftSrc.includes('toast.error(res.error)'));

  const proViewersSrc = fs.readFileSync(path.join(webRoot, 'components/preview/ProViewers.tsx'), 'utf8');
  assert.equal(proViewersSrc.includes('searchError'), false);
  assert.ok(proViewersSrc.includes("toast.error(res.error || 'search-failed')"));

  // 6. No dead no-op setNotice shims left behind across components
  for (const file of walkTsFiles(path.join(webRoot, 'components'))) {
    const src = fs.readFileSync(file, 'utf8');
    assert.equal(
      src.includes('const setNotice = useCallback((_msg'),
      false,
      `Found dead no-op setNotice shim in ${path.relative(webRoot, file)}`,
    );
  }
});
