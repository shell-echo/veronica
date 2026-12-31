import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import test from 'node:test';

import {
  UI_CAPABILITY_MANIFEST_MAX_BYTES,
  UI_CAPABILITY_MANIFEST_MAX_ITEMS,
  buildUiCapabilityManifestFromCatalog,
  createEmptyUiCapabilityManifest,
  fetchUiCapabilityManifest,
  isValidCapabilityId,
  parseUiCapabilityManifestJson,
  resolveManifestLocalizedText,
  serializeUiCapabilityManifest,
  validateUiCapabilityManifest,
} from '../lib/capabilities/uiCapabilityManifest.ts';

test('UiCapabilityManifestV1 validates, serializes, and resolves localized text cleanly', () => {
  const manifest = buildUiCapabilityManifestFromCatalog({
    appId: 'studio-enterprise',
    generatedAt: '2026-12-30T00:00:00Z',
    skills: [
      {
        id: 'skill.governance.audit',
        name: { en: 'Compliance Audit', 'zh-CN': '合规审计' },
        category: 'governance',
        description: { en: 'Audit tenant policies', 'zh-CN': '审计租户策略' },
        slashCommand: '/audit',
        pluginId: 'builtin.governance',
      },
      {
        id: 'skill.custom.brief',
        name: 'Brief Builder',
      },
    ],
    plugins: [
      {
        id: 'builtin.governance',
        name: { en: 'Built-in Governance', 'zh-CN': '内置治理视图' },
        description: { en: 'Core renderers', 'zh-CN': '核心渲染器' },
      },
      {
        id: 'plugin.vendor-plain',
        name: 'Vendor Plain Plugin',
        description: 'Plain English plugin',
      },
    ],
    extensionPages: [
      {
        slug: 'analytics',
        title: { en: 'Analytics', 'zh-CN': '分析看板', fr: 'Analytique' },
        description: { en: 'Live metrics', 'zh-CN': '实时指标' },
      },
    ],
  });

  assert.equal(manifest.version, 1);
  assert.equal(manifest.app_id, 'studio-enterprise');
  assert.equal(manifest.ui_skills.length, 2);
  assert.equal(manifest.ui_extensions.length, 3);
  assert.equal(manifest.ui_extensions[2]?.id, 'ext.analytics');
  assert.equal(manifest.ui_extensions[2]?.slug, 'analytics');

  assert.equal(resolveManifestLocalizedText(manifest.ui_skills[0]?.name, 'en'), 'Compliance Audit');
  assert.equal(resolveManifestLocalizedText(manifest.ui_skills[0]?.name, 'zh-CN'), '合规审计');
  assert.equal(resolveManifestLocalizedText(manifest.ui_skills[1]?.name, 'zh-CN'), 'Brief Builder');
  assert.equal(resolveManifestLocalizedText(manifest.ui_extensions[0]?.name, 'zh-CN'), '内置治理视图');
  assert.equal(resolveManifestLocalizedText(manifest.ui_extensions[0]?.description, 'zh-CN'), '核心渲染器');
  assert.equal(resolveManifestLocalizedText(manifest.ui_extensions[1]?.name, 'zh-CN'), 'Vendor Plain Plugin');
  assert.equal(resolveManifestLocalizedText(manifest.ui_extensions[2]?.name, 'zh-TW'), '分析看板');
  assert.equal(resolveManifestLocalizedText(manifest.ui_extensions[2]?.name, 'fr-CA'), 'Analytique');

  const json = serializeUiCapabilityManifest(manifest);
  const reparsed = parseUiCapabilityManifestJson(json);
  assert.equal(reparsed.ok, true);
  if (reparsed.ok) {
    assert.deepEqual(reparsed.manifest, manifest);
  }
});

test('UiCapabilityManifestV1 rejects malformed inputs, bad IDs, duplicates, secret fields, and oversized payloads', () => {
  // Unsupported version
  assert.equal(
    validateUiCapabilityManifest({ version: 2, app_id: 'demo', ui_skills: [], ui_extensions: [] }).ok,
    false,
  );

  // Invalid app_id
  assert.equal(
    validateUiCapabilityManifest({ version: 1, app_id: '../evil', ui_skills: [], ui_extensions: [] }).ok,
    false,
  );

  // Unexpected/secret top-level or nested fields rejected fail-closed
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      api_token: 'secret-value',
      ui_skills: [],
      ui_extensions: [],
    }).ok,
    false,
  );
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      ui_skills: [{ id: 'skill.ok', name: 'Ok', secret: 'nope' }],
      ui_extensions: [],
    }).ok,
    false,
  );

  // Invalid skill ID (uppercase, spaces, traversal)
  assert.equal(isValidCapabilityId('skill.valid_1-a'), true);
  assert.equal(isValidCapabilityId('Skill.Uppercase'), false);
  assert.equal(isValidCapabilityId('../escape'), false);
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      ui_skills: [{ id: 'Bad ID!', name: 'Bad' }],
      ui_extensions: [],
    }).ok,
    false,
  );

  // Duplicate skill / extension IDs rejected
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      ui_skills: [
        { id: 'skill.dup', name: 'A' },
        { id: 'skill.dup', name: 'B' },
      ],
      ui_extensions: [],
    }).ok,
    false,
  );
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      ui_skills: [],
      ui_extensions: [
        { id: 'ext.dup', name: 'A' },
        { id: 'ext.dup', name: 'B' },
      ],
    }).ok,
    false,
  );

  // Invalid slash command and slug rejected
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      ui_skills: [{ id: 'skill.a', name: 'A', slash_command: 'missing-slash' }],
      ui_extensions: [],
    }).ok,
    false,
  );
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      ui_skills: [],
      ui_extensions: [{ id: 'ext.a', name: 'A', slug: '../bad' }],
    }).ok,
    false,
  );

  // Invalid localized maps rejected fail-closed (prototype keys, bad locale tags, empty, duplicate case, > 16 locales)
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      ui_skills: [],
      ui_extensions: [{ id: 'ext.empty', name: {} }],
    }).ok,
    false,
  );
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      ui_skills: [],
      ui_extensions: [{ id: 'ext.bad-loc', name: { 'en_US!': 'Bad' } }],
    }).ok,
    false,
  );
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      ui_skills: [],
      ui_extensions: [{ id: 'ext.proto', name: JSON.parse('{"__proto__":"pollute","en":"Ok"}') }],
    }).ok,
    false,
  );
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      ui_skills: [],
      ui_extensions: [{ id: 'ext.dup-case', name: { en: 'A', EN: 'B' } }],
    }).ok,
    false,
  );
  const tooManyLocales: Record<string, string> = {};
  for (let i = 0; i < 17; i += 1) {
    tooManyLocales[`en-${i}`] = `Label ${i}`;
  }
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      ui_skills: [],
      ui_extensions: [{ id: 'ext.many', name: tooManyLocales }],
    }).ok,
    false,
  );

  // Valid multi-locale map with `default` and BCP-47 tags passes
  const multiLocaleRes = validateUiCapabilityManifest({
    version: 1,
    app_id: 'demo',
    ui_skills: [{ id: 'skill.i18n', name: { default: 'Fallback', 'zh-CN': '中文技能', 'ja-JP': 'スキル' } }],
    ui_extensions: [
      {
        id: 'ext.i18n',
        name: { default: 'Default Ext', 'zh-CN': '中文扩展' },
        description: { en: 'Desc EN', 'zh-CN': '中文描述' },
      },
    ],
  });
  assert.equal(multiLocaleRes.ok, true);
  if (multiLocaleRes.ok) {
    assert.equal(resolveManifestLocalizedText(multiLocaleRes.manifest.ui_extensions[0]?.name, 'de-DE'), 'Default Ext');
    assert.equal(resolveManifestLocalizedText(multiLocaleRes.manifest.ui_extensions[0]?.name, 'zh-CN'), '中文扩展');
  }

  // Bounded item count & byte cap
  const tooManySkills = Array.from({ length: UI_CAPABILITY_MANIFEST_MAX_ITEMS + 1 }, (_, i) => ({
    id: `skill.n${i}`,
    name: `Skill ${i}`,
  }));
  assert.equal(
    validateUiCapabilityManifest({
      version: 1,
      app_id: 'demo',
      ui_skills: tooManySkills,
      ui_extensions: [],
    }).ok,
    false,
  );

  const oversizedJson = JSON.stringify({
    version: 1,
    app_id: 'demo',
    ui_skills: [{ id: 'skill.big', name: 'x'.repeat(UI_CAPABILITY_MANIFEST_MAX_BYTES) }],
    ui_extensions: [],
  });
  const bigRes = parseUiCapabilityManifestJson(oversizedJson);
  assert.equal(bigRes.ok, false);
  if (!bigRes.ok) {
    assert.equal(bigRes.error, 'manifest-payload-too-large');
  }
});

test('fetchUiCapabilityManifest parses valid responses and falls back cleanly on errors', async () => {
  const validManifest = {
    version: 1 as const,
    app_id: 'app-one',
    ui_skills: [{ id: 'skill.alpha', name: 'Alpha' }],
    ui_extensions: [{ id: 'plugin.alpha', name: 'Alpha Ext' }],
  };

  const okRes = await fetchUiCapabilityManifest({
    fetchImpl: (async () => Response.json(validManifest, { status: 200 })) as typeof fetch,
  });
  assert.equal(okRes.ok, true);
  assert.deepEqual(okRes.manifest, validManifest);

  const errRes = await fetchUiCapabilityManifest({
    fetchImpl: (async () => Response.json({ error: 'unavailable' }, { status: 500 })) as typeof fetch,
  });
  assert.equal(errRes.ok, false);
  assert.deepEqual(errRes.manifest, createEmptyUiCapabilityManifest());

  const corruptRes = await fetchUiCapabilityManifest({
    fetchImpl: (async () =>
      Response.json({ version: 1, app_id: 'bad', secret: 'leak', ui_skills: [], ui_extensions: [] })) as typeof fetch,
  });
  assert.equal(corruptRes.ok, false);
  assert.deepEqual(corruptRes.manifest, createEmptyUiCapabilityManifest());
});

test('Control Plane CapabilityGovernancePanel and TenantApplicationsPanel have zero compile-time import of studio.config and preserve UI stability', () => {
  const webRoot = resolve(import.meta.dirname, '..');
  const panelSrc = readFileSync(resolve(webRoot, 'components/admin/CapabilityGovernancePanel.tsx'), 'utf8');
  const tenantAppsSrc = readFileSync(resolve(webRoot, 'components/tenant/TenantApplicationsPanel.tsx'), 'utf8');
  const manifestLibSrc = readFileSync(resolve(webRoot, 'lib/capabilities/uiCapabilityManifest.ts'), 'utf8');

  let totalCheckboxLabels = 0;
  for (const [label, src] of [
    ['CapabilityGovernancePanel', panelSrc],
    ['TenantApplicationsPanel', tenantAppsSrc],
  ] as const) {
    // Zero compile-time coupling to studio.config or plugins/registry in Control Plane / Tenant Console
    assert.equal(/studio\.config/.test(src), false, `${label} must NOT import studio.config`);
    assert.equal(/\bstudioConfig\b/.test(src), false, `${label} must NOT reference studioConfig`);
    assert.equal(
      /from\s+['"]@\/plugins\/registry['"]/.test(src),
      false,
      `${label} must NOT import @/plugins/registry`,
    );

    // Consumes pure-JSON manifest loader + manual ID fallback
    assert.ok(src.includes("from '@/lib/capabilities/uiCapabilityManifest'"));
    assert.ok(src.includes('fetchUiCapabilityManifest'));
    assert.ok(src.includes('parseManualIdTokens'));

    // Checkbox grid labels include min-w-0 for layout stability
    const checkboxLabelMatches = src.match(/<label[\s\S]*?className="[^"]*cursor-pointer[^"]*"/g) ?? [];
    assert.ok(checkboxLabelMatches.length >= 4, `expected checkbox grid labels in ${label}`);
    for (const labelSnippet of checkboxLabelMatches) {
      assert.ok(labelSnippet.includes('min-w-0'), `${label} checkbox grid label missing min-w-0: ${labelSnippet}`);
    }
    totalCheckboxLabels += checkboxLabelMatches.length;
  }
  assert.ok(totalCheckboxLabels >= 8, 'expected combined checkbox grid labels >= 8');

  // uiCapabilityManifest.ts stays 100% zero-React and zero-Next
  assert.equal(/from\s+['"]react['"]/.test(manifestLibSrc), false, 'uiCapabilityManifest must not import react');
  assert.equal(/from\s+['"]next(?:\/[^'"]*)?['"]/.test(manifestLibSrc), false, 'uiCapabilityManifest must not import next/*');
});
