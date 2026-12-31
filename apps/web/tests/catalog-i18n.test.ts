import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import test from 'node:test';

import {
  BUILTIN_EXTENSION_LABELS,
  BUILTIN_GOVERNED_MODULE_LABELS,
  BUILTIN_SANDBOX_PROFILE_LABELS,
  BUILTIN_SKILL_PACKAGE_LABELS,
  normalizeSandboxProfileKey,
  resolveCatalogEntryDisplay,
  resolveCatalogLocalizedText,
  resolveCatalogNoteText,
  resolveExtensionDisplay,
  resolveGovernedModuleDisplay,
  resolveSandboxProfileDisplay,
  resolveSkillPackageDisplay,
} from '../lib/i18n/catalogLabels.ts';
import { parseUiCapabilityManifestJson } from '../lib/capabilities/uiCapabilityManifest.ts';
import * as sdk from '../sdk/index.ts';
import { resolveLocalizedText } from '../plugins/registry.ts';

test('resolveLocalizedText & resolveCatalogLocalizedText follow deterministic BCP-47 fallback chain', () => {
  const multi = {
    default: 'Default Title',
    en: 'English Title',
    'zh-CN': '简体中文标题',
    fr: 'Titre Français',
  };

  assert.equal(resolveCatalogLocalizedText('Plain Label', 'zh-CN'), 'Plain Label');
  assert.equal(resolveLocalizedText(multi, 'zh-CN'), '简体中文标题');
  assert.equal(resolveLocalizedText(multi, 'zh-cn'), '简体中文标题');
  assert.equal(resolveLocalizedText(multi, 'zh-TW'), '简体中文标题');
  assert.equal(resolveLocalizedText(multi, 'zh'), '简体中文标题');
  assert.equal(resolveLocalizedText(multi, 'fr-CA'), 'Titre Français');
  assert.equal(resolveLocalizedText(multi, 'de-DE'), 'Default Title');

  // Falls back to en, then first non-empty own string
  assert.equal(resolveCatalogLocalizedText({ en: 'Only EN', ja: '日本語' }, 'es-ES'), 'Only EN');
  assert.equal(resolveCatalogLocalizedText({ ja: '日本語' }, 'es-ES'), '日本語');
  assert.equal(resolveCatalogLocalizedText({}, 'en'), '');
  assert.equal(resolveCatalogLocalizedText(undefined, 'en'), '');

  // Prototype-pollution safe: inherited keys like toString are never treated as locale matches
  assert.equal(resolveCatalogLocalizedText({ en: 'Safe' }, 'toString'), 'Safe');
});

test('Tier 1 downstream overrides take precedence over author LocalizedText and built-in catalog labels', () => {
  const overrides = {
    'catalog.sandbox_profile.browser.name': '企业浏览器沙箱',
    'catalog.sandbox_profile.browser.description': '定制化企业隔离浏览器。',
    'catalog.governed_module.audit_summary_module.name': '合规摘要服务',
    'catalog.skill_package.deep-research.name': '投研深度报告',
    'catalog.extension.plugin.acme.name': 'Acme 定制工作台',
    'catalog.note.local_projection_async_probe': '企业定制探活说明。',
  };

  // Canonical URN normalizes to `browser` and hits Tier-1 override cleanly
  const sbxUrn = resolveSandboxProfileDisplay(
    'veronica.sandbox.browser@1.0.0/browser-semantic-v1',
    'zh-CN',
    overrides,
  );
  assert.equal(sbxUrn.label, '企业浏览器沙箱');
  assert.equal(sbxUrn.description, '定制化企业隔离浏览器。');
  assert.equal(sbxUrn.secondaryId, 'veronica.sandbox.browser@1.0.0/browser-semantic-v1');

  // Direct URN override takes priority over normalized short-key override
  const directUrn = resolveSandboxProfileDisplay(
    'veronica.sandbox.browser@1.0.0/browser-semantic-v1',
    'zh-CN',
    {
      ...overrides,
      'catalog.sandbox_profile.veronica.sandbox.browser@1.0.0/browser-semantic-v1.name': '精确 URN 覆盖',
    },
  );
  assert.equal(directUrn.label, '精确 URN 覆盖');

  // Tier 1 beats Tier 2 author-provided multi-locale map
  const ext = resolveExtensionDisplay(
    {
      id: 'plugin.acme',
      name: { en: 'Acme Plugin', 'zh-CN': '作者中文名' },
      description: { en: 'Author desc', 'zh-CN': '作者描述' },
    },
    'zh-CN',
    overrides,
  );
  assert.equal(ext.label, 'Acme 定制工作台');
  assert.equal(ext.description, '作者描述');
  assert.equal(ext.secondaryId, 'plugin.acme');

  assert.equal(
    resolveGovernedModuleDisplay('audit_summary_module', 'zh-CN', overrides).label,
    '合规摘要服务',
  );
  assert.equal(
    resolveSkillPackageDisplay('deep-research', 'zh-CN', overrides).label,
    '投研深度报告',
  );
  assert.equal(
    resolveCatalogNoteText('local_projection_async_probe', 'raw fallback', 'zh-CN', overrides),
    '企业定制探活说明。',
  );
});

test('Tier 2 author-provided LocalizedText and plain strings work cleanly without requiring i18n', () => {
  // Multi-locale custom module
  const localizedMod = resolveGovernedModuleDisplay(
    {
      id: 'custom_ledger_module',
      name: 'custom_ledger_module',
      display_name_i18n: { en: 'Ledger Verifier', 'zh-CN': '账本核验模块' },
      description: 'Fallback English',
      description_i18n: { en: 'Verify ledger entries.', 'zh-CN': '核验账本条目。' },
    },
    'zh-CN',
  );
  assert.equal(localizedMod.label, '账本核验模块');
  assert.equal(localizedMod.secondaryId, 'custom_ledger_module');
  assert.equal(localizedMod.description, '核验账本条目。');

  // Unlocalized plain-string custom plugin (zero i18n required)
  const plainExt = resolveExtensionDisplay(
    {
      id: 'plugin.vendor-tool',
      name: 'Vendor Analytics',
      description: 'Plain English vendor description',
    },
    'zh-CN',
  );
  assert.equal(plainExt.label, 'Vendor Analytics');
  assert.equal(plainExt.secondaryId, 'plugin.vendor-tool');
  assert.equal(plainExt.description, 'Plain English vendor description');

  // Unlocalized custom skill package preserves plain description via Tier-4 fallback
  const plainSkill = resolveSkillPackageDisplay(
    {
      name: 'ext.acme.invoice-check',
      description: 'Validate invoice totals.',
    },
    'zh-CN',
  );
  assert.equal(plainSkill.label, 'ext.acme.invoice-check');
  assert.equal(plainSkill.secondaryId, undefined);
  assert.equal(plainSkill.description, 'Validate invoice totals.');
});

test('Tier 3 built-in catalog dictionaries cover all 10 sandbox profiles, 4 modules, 5 skill packages, and 2 core extensions', () => {
  const expectedProfiles = [
    'browser',
    'code_interpreter',
    'document_render',
    'exec',
    'files',
    'observation',
    'recording',
    'takeover',
    'web_preview',
    'workspace',
  ];
  assert.deepEqual(Object.keys(BUILTIN_SANDBOX_PROFILE_LABELS).sort(), expectedProfiles);

  for (const alias of expectedProfiles) {
    const urn = `veronica.sandbox.${alias}@1.0.0/${alias.replaceAll('_', '-')}-v1`;
    assert.equal(normalizeSandboxProfileKey(urn), alias);
    const zh = resolveSandboxProfileDisplay(urn, 'zh-CN');
    const en = resolveSandboxProfileDisplay(alias, 'en');
    assert.ok(zh.label.length > 0 && zh.label !== alias, `missing zh-CN label for ${alias}`);
    assert.ok(en.label.length > 0 && en.label !== alias, `missing en label for ${alias}`);
    assert.equal(zh.secondaryId, urn);
    assert.equal(en.secondaryId, alias);
    assert.ok(zh.description && zh.description.length > 0);
  }

  const expectedModules = [
    'audit_summary_module',
    'echo_governed_module',
    'json_policy_eval_module',
    'workspace_search_module',
  ];
  assert.deepEqual(Object.keys(BUILTIN_GOVERNED_MODULE_LABELS).sort(), expectedModules);
  for (const modId of expectedModules) {
    // Even when backend sets `name === id`, Tier 3 resolves the localized human name
    const zh = resolveGovernedModuleDisplay({ id: modId, name: modId, description: '' }, 'zh-CN');
    const en = resolveGovernedModuleDisplay(modId.replaceAll('_', '-'), 'en');
    assert.ok(zh.label !== modId);
    assert.equal(zh.secondaryId, modId);
    assert.ok(en.label !== modId);
    assert.ok(zh.description && zh.description.length > 0);
  }

  const expectedSkills = [
    'data-analysis-viz',
    'deep-research',
    'document-export',
    'frontend-design',
    'ppt-generation',
  ];
  assert.deepEqual(Object.keys(BUILTIN_SKILL_PACKAGE_LABELS).sort(), expectedSkills);
  for (const pkg of expectedSkills) {
    const zh = resolveSkillPackageDisplay(
      { name: pkg, description: 'English fallback description from registry.json' },
      'zh-CN',
    );
    const en = resolveSkillPackageDisplay(pkg, 'en');
    assert.ok(zh.label !== pkg);
    assert.equal(zh.secondaryId, pkg);
    assert.ok(en.label !== pkg);
    // Built-in Chinese description overrides plain English registry fallback in zh-CN
    assert.notEqual(zh.description, 'English fallback description from registry.json');
  }

  assert.deepEqual(
    Object.keys(BUILTIN_EXTENSION_LABELS).sort(),
    ['builtin.governance', 'plugin.starter-templates'],
  );
  assert.equal(resolveExtensionDisplay('builtin.governance', 'zh-CN').label, '内置治理与审计视图');
  assert.equal(resolveExtensionDisplay('plugin.starter-templates', 'zh-CN').label, '内置工作区技能模板');
});

test('Tier 4 graceful fallback omits duplicate secondaryId and resolves note_code with custom fallback', () => {
  const unknownMod = resolveGovernedModuleDisplay({ id: 'custom_raw_mod', name: 'custom_raw_mod' }, 'zh-CN');
  assert.equal(unknownMod.label, 'custom_raw_mod');
  assert.equal(unknownMod.secondaryId, undefined);

  const unknownProfile = resolveSandboxProfileDisplay('custom_gpu_slot', 'en');
  assert.equal(unknownProfile.label, 'custom_gpu_slot');
  assert.equal(unknownProfile.secondaryId, undefined);

  const caseMatch = resolveCatalogEntryDisplay({
    kind: 'extension',
    id: 'plugin.my-app',
    displayName: 'PLUGIN.MY-APP',
    locale: 'en',
  });
  assert.equal(caseMatch.label, 'plugin.my-app');
  assert.equal(caseMatch.secondaryId, undefined);

  // Structured note_code resolution & custom fallback
  assert.equal(
    resolveCatalogNoteText(
      'local_projection_async_probe',
      'Read-only local projection; live upstream probes run asynchronously outside GET catalog.',
      'zh-CN',
    ),
    '仅展示本地治理投影；实时探活在目录查询之外异步执行。',
  );
  assert.ok(
    resolveCatalogNoteText('local_projection_async_probe', 'raw', 'en').includes('local governance projection'),
  );
  assert.equal(
    resolveCatalogNoteText('unknown_vendor_note_code', 'Custom provider maintenance window at 02:00 UTC.', 'zh-CN'),
    'Custom provider maintenance window at 02:00 UTC.',
  );
  assert.equal(
    resolveCatalogNoteText(undefined, 'Legacy plain backend note.', 'zh-CN'),
    'Legacy plain backend note.',
  );
});

test('First-party StudioPlugins declare clean bilingual name & description and SDK re-exports catalogLabels', () => {
  const webRoot = resolve(import.meta.dirname, '..');
  const firstPartyPluginFiles: Array<[string, string, string]> = [
    ['plugins/builtins.tsx', 'builtin.governance', '内置治理与审计视图'],
    ['plugins/starterTemplates.tsx', 'plugin.starter-templates', '内置工作区技能模板'],
    ['plugins/wechat/plugin.tsx', 'plugin.wechat-article', '公众号互动推文工作台'],
    ['plugins/xiaohongshu/plugin.tsx', 'plugin.xiaohongshu-note', '小红书互动图文工作台'],
  ];
  for (const [rel, pluginId, expectedZh] of firstPartyPluginFiles) {
    const src = readFileSync(resolve(webRoot, rel), 'utf8');
    assert.ok(src.includes(`id: '${pluginId}'`), `${rel} missing plugin id ${pluginId}`);
    assert.ok(src.includes(expectedZh), `${rel} missing zh-CN plugin title ${expectedZh}`);
    assert.match(src, /name:\s*\{\s*en:\s*'[^']+',\s*'zh-CN':\s*'[^']+'\s*\}/, `${rel} plugin name must be bilingual LocalizedText`);
    assert.match(src, /description:\s*\{\s*en:\s*[\s\S]*?'zh-CN':\s*'[^']+'/, `${rel} plugin description must be bilingual LocalizedText`);
  }

  // If the build-time manifest exists (after pnpm build), verify it validates and resolves localized extensions
  const builtManifestPath = resolve(webRoot, 'dist/studio/ui-capabilities.manifest.json');
  if (existsSync(builtManifestPath)) {
    const parsed = parseUiCapabilityManifestJson(readFileSync(builtManifestPath, 'utf8'));
    assert.equal(parsed.ok, true, 'built ui-capabilities.manifest.json must pass strict schema validation');
    if (parsed.ok) {
      for (const ext of parsed.manifest.ui_extensions) {
        const zh = resolveExtensionDisplay(ext, 'zh-CN');
        const en = resolveExtensionDisplay(ext, 'en');
        assert.ok(zh.label && zh.label !== ext.id, `manifest extension ${ext.id} missing zh-CN label`);
        assert.ok(en.label && en.label !== ext.id, `manifest extension ${ext.id} missing en label`);
        assert.notEqual(zh.label, en.label, `manifest extension ${ext.id} should localize between en and zh-CN`);
        assert.equal(zh.secondaryId, ext.id);
      }
    }
  }

  assert.equal(typeof sdk.resolveCatalogEntryDisplay, 'function');
  assert.equal(typeof sdk.resolveSandboxProfileDisplay, 'function');
  assert.equal(typeof sdk.resolveGovernedModuleDisplay, 'function');
  assert.equal(typeof sdk.resolveSkillPackageDisplay, 'function');
  assert.equal(typeof sdk.resolveExtensionDisplay, 'function');
  assert.equal(typeof sdk.resolveCatalogNoteText, 'function');
});

test('catalogLabels.ts is strictly domain-neutral and zero-React; wired UI panels keep pure hygiene', () => {
  const webRoot = resolve(import.meta.dirname, '..');
  const labelsSrc = readFileSync(resolve(webRoot, 'lib/i18n/catalogLabels.ts'), 'utf8');

  assert.equal(
    /\bwechat\b|\bxiaohongshu\b|\bredbook\b|公众号|小红书/i.test(labelsSrc),
    false,
    'catalogLabels.ts must remain 100% domain-neutral with zero vertical brand terms',
  );
  assert.equal(/from\s+['"]react['"]/.test(labelsSrc), false);
  assert.equal(/from\s+['"]next(?:\/[^'"]*)?['"]/.test(labelsSrc), false);
  assert.equal(/studio\.config/.test(labelsSrc), false);

  const wiredPanels = [
    'components/tenant/TenantApplicationsPanel.tsx',
    'components/admin/CapabilityGovernancePanel.tsx',
    'components/capabilities/CapabilityHubClient.tsx',
    'components/capabilities/CapabilityDetailDialog.tsx',
    'components/admin/TenantCapabilitiesPanel.tsx',
  ];
  for (const rel of wiredPanels) {
    const src = readFileSync(resolve(webRoot, rel), 'utf8');
    assert.ok(src.includes('@/lib/i18n/catalogLabels'), `${rel} must consume catalogLabels`);
    assert.ok(src.includes('overrides'), `${rel} must pass Tier-1 overrides from useI18n()`);
    assert.equal(/['"]use client['"]/.test(src), false, `${rel} must not contain 'use client'`);
    assert.equal(/\btransition-all\b/.test(src), false, `${rel} must not use transition-all`);
  }

  const hubSrc = readFileSync(resolve(webRoot, 'components/capabilities/CapabilityHubClient.tsx'), 'utf8');
  assert.ok(hubSrc.includes('canAccessTenantConsole(sessionInfo)'));
  assert.ok(hubSrc.includes('/api-docs?view=guide'));
  assert.ok(hubSrc.includes('resolveCatalogNoteText'));
});
