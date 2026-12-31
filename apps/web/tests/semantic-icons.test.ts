import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import test from 'node:test';

const webRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const semanticIconsPath = path.join(webRoot, 'components/ui/semanticIcons.tsx');
const fileTypeIconPath = path.join(webRoot, 'components/preview/FileTypeIcon.tsx');

const CANONICAL_SANDBOX_PROFILES = [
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
] as const;

const BUILTIN_GOVERNED_MODULES = [
  'audit_summary_module',
  'echo_governed_module',
  'json_policy_eval_module',
  'workspace_search_module',
] as const;

const BACKEND_SKILLS = [
  'data-analysis-viz',
  'deep-research',
  'document-export',
  'frontend-design',
  'ppt-generation',
] as const;

const SKILL_CATEGORIES = [
  'governance',
  'document',
  'research',
  'analysis',
  'automation',
  'coding',
  'creative',
  'media',
  'general',
  'engineering',
  'data',
  'custom',
] as const;

const ADMIN_SECTIONS = [
  'tenants',
  'capabilities',
  'providers',
  'models',
  'routing',
  'rbac',
  'budget',
  'audit',
  'grants',
  'modules',
  'sandboxes',
  'preview',
  'storage',
  'mcp',
  'applications',
  'projects',
  'library',
  'security',
  'watermark',
  'share',
] as const;

const STATUS_VALUES = [
  'ready',
  'active',
  'enabled',
  'healthy',
  'dependencies_satisfied',
  'pending',
  'requires_config_or_approval',
  'degraded',
  'draft',
  'discoverable',
  'unavailable',
  'temporarily_unavailable',
  'suspended',
  'revoked',
  'disabled',
  'error',
  'frozen',
] as const;

const SEMANTIC_TONES = [
  'neutral',
  'blue',
  'emerald',
  'amber',
  'violet',
  'rose',
  'cyan',
  'indigo',
] as const;

test('semanticIcons.tsx enforces strict domain neutrality, zero external URLs, zero internal jargon, and zero transition-all', () => {
  const src = fs.readFileSync(semanticIconsPath, 'utf8');

  // Strictly zero vertical business terms (domain-neutral platform primitive)
  assert.equal(
    /\b(?:wechat|xiaohongshu|redbook|douyin|tiktok|weibo)\b/i.test(src),
    false,
    'semanticIcons.tsx must remain strictly domain-neutral without vertical business terms',
  );

  // Zero internal blueprint / contract / wave / remediation jargon
  assert.equal(
    /\b(?:BP0[1-9](?:R\d+)?|B0[78]|CT\d{2,3}|Track[- ]?2|CAP-\d{2}|Wave\s*\d+[A-Za-z]?|P[0-2]-\d{2})\b/i.test(src),
    false,
    'semanticIcons.tsx must not contain internal blueprint/contract/remediation jargon',
  );

  // Zero external asset URLs, scripts, or broad transition-all
  assert.equal(/https?:\/\//i.test(src), false, 'semanticIcons.tsx must contain zero external URLs');
  assert.equal(/<script\b/i.test(src), false, 'semanticIcons.tsx must contain zero <script> tags');
  assert.equal(/\btransition-all\b/.test(src), false, 'semanticIcons.tsx must not use transition-all');
  assert.equal(/from\s+['"]next(?:\/[^'"]*)?['"]/.test(src), false, 'semanticIcons.tsx must not import next/*');

  // FileTypeIcon.tsx must remain pure monochrome currentColor without hardcoded hex fills
  const fileIconSrc = fs.readFileSync(fileTypeIconPath, 'utf8');
  assert.equal(
    /#[0-9a-fA-F]{3,8}\b/.test(fileIconSrc),
    false,
    'FileTypeIcon.tsx must contain zero hardcoded hex colors',
  );
  assert.ok(
    fileIconSrc.includes('currentColor') && fileIconSrc.includes('text-muted-foreground'),
    'FileTypeIcon.tsx must render monochrome SVGs using currentColor and text-muted-foreground',
  );
});

test('semanticIcons.tsx renders all sandbox profiles, governed modules, skills, extensions, statuses, and admin sections cleanly', async () => {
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
    const mod = (await server.ssrLoadModule('/components/ui/semanticIcons.tsx')) as {
      SectionIconBadge: React.ComponentType<{
        icon: React.ReactNode;
        tone?: string;
        size?: 'sm' | 'md';
        className?: string;
      }>;
      CapabilityProfileIcon: React.ComponentType<{
        profileId: string | null | undefined;
        className?: string;
        badged?: boolean;
        size?: 'sm' | 'md';
      }>;
      GovernedModuleIcon: React.ComponentType<{
        moduleId: string | null | undefined;
        sourceKind?: string | null;
        className?: string;
        badged?: boolean;
      }>;
      SkillVisualIcon: React.ComponentType<{
        skillId?: string | null;
        category?: string | null;
        className?: string;
        badged?: boolean;
      }>;
      ExtensionVisualIcon: React.ComponentType<{
        extensionId?: string | null;
        category?: string | null;
        className?: string;
        badged?: boolean;
      }>;
      StatusBadgeIcon: React.ComponentType<{
        status: string | null | undefined;
        className?: string;
      }>;
      AdminSectionIcon: React.ComponentType<{
        section: string;
        className?: string;
        badged?: boolean;
        size?: 'sm' | 'md';
      }>;
      resolveCapabilityProfileVisual: (profileId: string | null | undefined) => { icon: unknown; tone: string };
      resolveGovernedModuleVisual: (
        moduleId: string | null | undefined,
        sourceKind?: string | null,
      ) => { icon: unknown; tone: string };
      resolveSkillVisual: (skillId?: string | null, category?: string | null) => { icon: unknown; tone: string };
      resolveExtensionVisual: (
        extensionId?: string | null,
        category?: string | null,
      ) => { icon: unknown; tone: string };
      resolveStatusVisual: (status: string | null | undefined) => { icon: unknown; tone: string };
      resolveAdminSectionVisual: (section: string | null | undefined) => { icon: unknown; tone: string };
    };

    const assertCleanSvgHtml = (html: string, label: string) => {
      assert.ok(html.includes('<svg'), `${label} must render an inline <svg>`);
      assert.ok(html.includes('aria-hidden="true"'), `${label} must mark decorative icon aria-hidden="true"`);
      const scrubbed = html.replace(/xmlns="http:\/\/www\.w3\.org\/2000\/svg"/g, '');
      assert.equal(
        /https?:\/\/|data:|javascript:|<script|<image|<foreignObject/i.test(scrubbed),
        false,
        `${label} must not emit external URLs or scripts`,
      );
    };

    // 1. SectionIconBadge sizes & all tones (decorative tones stay monochrome neutral; status tones stay restrained)
    for (const tone of SEMANTIC_TONES) {
      const smHtml = renderToStaticMarkup(
        React.createElement(mod.SectionIconBadge, {
          tone,
          size: 'sm',
          icon: React.createElement(mod.StatusBadgeIcon, { status: 'ready' }),
        }),
      );
      assert.ok(smHtml.includes('size-7'), `SectionIconBadge(sm, ${tone}) must use size-7`);
      assert.ok(smHtml.includes('shrink-0'), `SectionIconBadge(sm, ${tone}) must include shrink-0`);
      if (['neutral', 'blue', 'violet', 'cyan', 'indigo'].includes(tone)) {
        assert.ok(
          smHtml.includes('bg-muted/55') && smHtml.includes('text-foreground/80'),
          `SectionIconBadge(${tone}) must render monochrome neutral`,
        );
      }
      assertCleanSvgHtml(smHtml, `SectionIconBadge(sm, ${tone})`);

      const mdHtml = renderToStaticMarkup(
        React.createElement(mod.SectionIconBadge, {
          tone,
          size: 'md',
          icon: React.createElement(mod.StatusBadgeIcon, { status: 'ready' }),
        }),
      );
      assert.ok(mdHtml.includes('size-8'), `SectionIconBadge(md, ${tone}) must use size-8`);
      assertCleanSvgHtml(mdHtml, `SectionIconBadge(md, ${tone})`);
    }

    // 2. All 10 canonical sandbox profiles + canonical ref parsing + unknown fallback
    const profileIconSet = new Set<unknown>();
    for (const profileId of CANONICAL_SANDBOX_PROFILES) {
      const resolved = mod.resolveCapabilityProfileVisual(profileId);
      assert.notEqual(resolved.tone, 'neutral', `Canonical profile ${profileId} must have a non-neutral tone`);
      profileIconSet.add(resolved.icon);

      const inlineHtml = renderToStaticMarkup(
        React.createElement(mod.CapabilityProfileIcon, { profileId }),
      );
      const badgedHtml = renderToStaticMarkup(
        React.createElement(mod.CapabilityProfileIcon, { profileId, badged: true }),
      );
      assertCleanSvgHtml(inlineHtml, `CapabilityProfileIcon(${profileId})`);
      assertCleanSvgHtml(badgedHtml, `CapabilityProfileIcon(${profileId}, badged)`);
      assert.ok(inlineHtml.includes('text-muted-foreground'), `Inline CapabilityProfileIcon(${profileId}) must be monochrome neutral`);
      assert.ok(badgedHtml.includes('<span'), `Badged CapabilityProfileIcon(${profileId}) must wrap in badge span`);
      assert.ok(
        badgedHtml.includes('bg-muted/55') && badgedHtml.includes('text-foreground/80'),
        `Badged CapabilityProfileIcon(${profileId}) must render monochrome neutral`,
      );
    }
    assert.equal(profileIconSet.size, CANONICAL_SANDBOX_PROFILES.length, 'Each of the 10 sandbox profiles should have a distinct semantic icon');
    assert.equal(
      mod.resolveCapabilityProfileVisual('veronica.sandbox.browser@1.0.0/browser-semantic-v1').icon,
      mod.resolveCapabilityProfileVisual('browser').icon,
    );
    const fallbackProfile = mod.resolveCapabilityProfileVisual('unknown_profile_xyz');
    assert.equal(fallbackProfile.tone, 'neutral');
    assertCleanSvgHtml(
      renderToStaticMarkup(React.createElement(mod.CapabilityProfileIcon, { profileId: 'unknown_profile_xyz' })),
      'CapabilityProfileIcon(fallback)',
    );

    // 3. Built-in governed modules, MCP tools, generic governed modules, and fallback
    const modIcons = new Set<unknown>();
    for (const moduleId of BUILTIN_GOVERNED_MODULES) {
      const visual = mod.resolveGovernedModuleVisual(moduleId);
      assert.notEqual(visual.tone, 'neutral', `Built-in module ${moduleId} must have a distinct tone`);
      modIcons.add(visual.icon);
      assertCleanSvgHtml(
        renderToStaticMarkup(React.createElement(mod.GovernedModuleIcon, { moduleId, badged: true })),
        `GovernedModuleIcon(${moduleId})`,
      );
    }
    assert.equal(modIcons.size, BUILTIN_GOVERNED_MODULES.length);
    const mcpBySource = mod.resolveGovernedModuleVisual('custom_tool', 'mcp_projection');
    const mcpByPrefix = mod.resolveGovernedModuleVisual('mcp.docs.search');
    assert.equal(mcpBySource.tone, 'violet');
    assert.equal(mcpBySource.icon, mcpByPrefix.icon);
    const genericModule = mod.resolveGovernedModuleVisual('custom_check_module', 'governed');
    assert.equal(genericModule.tone, 'emerald');
    const fallbackTool = mod.resolveGovernedModuleVisual('mystery_tool');
    assert.equal(fallbackTool.tone, 'neutral');
    assertCleanSvgHtml(
      renderToStaticMarkup(React.createElement(mod.GovernedModuleIcon, { moduleId: 'mcp.docs.search' })),
      'GovernedModuleIcon(mcp)',
    );

    // 4. Backend skill packages + neutral categories + fallback
    const backendSkillIcons = new Set<unknown>();
    for (const skillId of BACKEND_SKILLS) {
      const visual = mod.resolveSkillVisual(skillId);
      assert.notEqual(visual.tone, 'neutral', `Backend skill ${skillId} must have a distinct tone`);
      backendSkillIcons.add(visual.icon);
      assertCleanSvgHtml(
        renderToStaticMarkup(React.createElement(mod.SkillVisualIcon, { skillId, badged: true })),
        `SkillVisualIcon(${skillId})`,
      );
    }
    assert.equal(backendSkillIcons.size, BACKEND_SKILLS.length);
    for (const category of SKILL_CATEGORIES) {
      const visual = mod.resolveSkillVisual(undefined, category);
      assert.ok(visual.icon, `Category ${category} must resolve to an icon`);
      assertCleanSvgHtml(
        renderToStaticMarkup(React.createElement(mod.SkillVisualIcon, { category })),
        `SkillVisualIcon(category=${category})`,
      );
    }

    // Domain-neutral workspace skill visual mappings (distinct icons for research, workflow, deck, brief/article, note/card/canvas, audit)
    const researchSkill = mod.resolveSkillVisual('skill.template.research', 'research');
    const workflowSkill = mod.resolveSkillVisual('skill.template.workflow', 'engineering');
    const deckSkill = mod.resolveSkillVisual('skill.template.deck', 'document');
    const briefSkill = mod.resolveSkillVisual('skill.template.brief', 'document');
    const articleSkill = mod.resolveSkillVisual('skill.custom.article', 'document');
    const auditSkill = mod.resolveSkillVisual('skill.governance.audit', 'governance');
    const noteSkill = mod.resolveSkillVisual('skill.custom.note', 'document');
    const cardSkill = mod.resolveSkillVisual('skill.custom.card', 'document');
    const canvasSkill = mod.resolveSkillVisual('skill.custom.canvas', 'document');

    assert.equal(researchSkill.icon, mod.resolveSkillVisual('deep-research').icon);
    assert.equal(workflowSkill.icon, mod.resolveSkillVisual(undefined, 'automation').icon);
    assert.equal(deckSkill.icon, mod.resolveSkillVisual('ppt-generation').icon);
    assert.equal(briefSkill.icon, mod.resolveSkillVisual(undefined, 'document').icon);
    assert.equal(articleSkill.icon, briefSkill.icon);
    assert.equal(auditSkill.icon, mod.resolveSkillVisual(undefined, 'governance').icon);
    assert.equal(noteSkill.tone, 'neutral');
    assert.equal(noteSkill.icon, cardSkill.icon);
    assert.equal(noteSkill.icon, canvasSkill.icon);
    assert.notEqual(noteSkill.icon, briefSkill.icon, 'note/card/canvas skills must have a distinct icon from generic document');
    assert.notEqual(deckSkill.icon, briefSkill.icon, 'deck skills must have a distinct icon from brief/document');
    assert.equal(
      new Set([researchSkill.icon, workflowSkill.icon, deckSkill.icon, briefSkill.icon, auditSkill.icon, noteSkill.icon]).size,
      6,
      'Core domain-neutral skill archetypes must resolve to distinct icons',
    );
    const noteBadgedHtml = renderToStaticMarkup(
      React.createElement(mod.SkillVisualIcon, { skillId: 'skill.custom.note', category: 'document', badged: true }),
    );
    assert.ok(
      noteBadgedHtml.includes('bg-muted/55') && noteBadgedHtml.includes('text-foreground/80'),
      'Badged SkillVisualIcon must render monochrome neutral',
    );
    assertCleanSvgHtml(noteBadgedHtml, 'SkillVisualIcon(skill.custom.note, badged)');

    // 5. Strictly domain-neutral extension icons (built-ins + neutral category/suffix heuristics + fallback)
    const govExt = mod.resolveExtensionVisual('builtin.governance');
    assert.equal(govExt.tone, 'emerald');
    const starterExt = mod.resolveExtensionVisual('plugin.starter-templates');
    assert.equal(starterExt.tone, 'indigo');
    const articleExt = mod.resolveExtensionVisual('pack.editorial-article');
    assert.equal(articleExt.tone, 'blue');
    const noteExt = mod.resolveExtensionVisual('pack.visual-note-canvas');
    assert.equal(noteExt.tone, 'violet');
    const unknownExt = mod.resolveExtensionVisual('custom.acme.plugin');
    assert.equal(unknownExt.tone, 'neutral');
    assert.notEqual(govExt.icon, starterExt.icon);
    assert.notEqual(articleExt.icon, noteExt.icon);
    assert.notEqual(articleExt.icon, unknownExt.icon);
    for (const extId of ['builtin.governance', 'plugin.starter-templates', 'pack.editorial-article', 'pack.visual-note', 'custom.unknown']) {
      assertCleanSvgHtml(
        renderToStaticMarkup(React.createElement(mod.ExtensionVisualIcon, { extensionId: extId, badged: true })),
        `ExtensionVisualIcon(${extId})`,
      );
    }

    // 6. Status badges
    for (const status of STATUS_VALUES) {
      const visual = mod.resolveStatusVisual(status);
      assert.notEqual(visual.tone, 'neutral', `Known status ${status} must resolve to a semantic tone`);
      assertCleanSvgHtml(
        renderToStaticMarkup(React.createElement(mod.StatusBadgeIcon, { status })),
        `StatusBadgeIcon(${status})`,
      );
    }
    assert.equal(mod.resolveStatusVisual('ready').tone, 'emerald');
    assert.equal(mod.resolveStatusVisual('dependencies_satisfied').tone, 'emerald');
    assert.equal(mod.resolveStatusVisual('pending').tone, 'amber');
    assert.equal(mod.resolveStatusVisual('requires_config_or_approval').tone, 'amber');
    assert.equal(mod.resolveStatusVisual('discoverable').tone, 'blue');
    assert.equal(mod.resolveStatusVisual('frozen').tone, 'cyan');
    assert.equal(mod.resolveStatusVisual('temporarily_unavailable').tone, 'rose');
    assert.equal(mod.resolveStatusVisual('revoked').tone, 'rose');
    assert.equal(mod.resolveStatusVisual('unknown_state').tone, 'neutral');

    // 7. All 20 Admin / Control Plane section icons + unknown fallback
    for (const section of ADMIN_SECTIONS) {
      const visual = mod.resolveAdminSectionVisual(section);
      assert.notEqual(visual.tone, 'neutral', `Admin section ${section} must have a semantic tone`);
      const badgedHtml = renderToStaticMarkup(
        React.createElement(mod.AdminSectionIcon, { section, badged: true }),
      );
      assert.ok(badgedHtml.includes('size-8'), `AdminSectionIcon(${section}, badged) defaults to md size-8`);
      assert.ok(
        badgedHtml.includes('bg-muted/55') && badgedHtml.includes('text-foreground/80'),
        `AdminSectionIcon(${section}, badged) must render monochrome neutral`,
      );
      assertCleanSvgHtml(badgedHtml, `AdminSectionIcon(${section})`);
    }
    assert.equal(mod.resolveAdminSectionVisual('custom-unmapped-section').tone, 'neutral');
    assertCleanSvgHtml(
      renderToStaticMarkup(React.createElement(mod.AdminSectionIcon, { section: 'custom-unmapped-section' })),
      'AdminSectionIcon(fallback)',
    );

    // 8. FileTypeIcon renders all 22 file types cleanly in monochrome currentColor without hex fills
    const fileTypeMod = (await server.ssrLoadModule('/components/preview/FileTypeIcon.tsx')) as {
      FileTypeIcon: React.ComponentType<{ filename?: string; format?: string; mediaType?: string; className?: string }>;
      resolveFileIconKind: (opts: { filename?: string; format?: string; mediaType?: string }) => string;
    };
    const sampleFiles: Array<[string, string]> = [
      ['report.pdf', 'pdf'],
      ['brief.docx', 'word'],
      ['deck.pptx', 'ppt'],
      ['sheet.xlsx', 'excel'],
      ['data.csv', 'csv'],
      ['README.md', 'markdown'],
      ['index.html', 'html'],
      ['logo.svg', 'svg'],
      ['photo.png', 'image'],
      ['clip.mp4', 'video'],
      ['track.mp3', 'audio'],
      ['config.json', 'json'],
      ['deploy.yaml', 'yaml'],
      ['main.py', 'python'],
      ['app.tsx', 'typescript'],
      ['util.js', 'javascript'],
      ['server.go', 'go'],
      ['run.sh', 'shell'],
      ['lib.rs', 'code'],
      ['notes.txt', 'text'],
      ['bundle.zip', 'archive'],
      ['blob.wasm', 'binary'],
    ];
    for (const [filename, expectedKind] of sampleFiles) {
      assert.equal(fileTypeMod.resolveFileIconKind({ filename }), expectedKind);
      const html = renderToStaticMarkup(React.createElement(fileTypeMod.FileTypeIcon, { filename }));
      assertCleanSvgHtml(html, `FileTypeIcon(${filename})`);
      assert.ok(html.includes('currentColor'), `FileTypeIcon(${filename}) must use currentColor`);
      assert.equal(/#[0-9a-fA-F]{3,8}\b/.test(html), false, `FileTypeIcon(${filename}) must emit zero hex colors`);
    }
  } finally {
    await server.close();
  }
});

test('workspace and share surfaces enforce monochrome icon conventions without rainbow skill badges or decorative violet accents', () => {
  const skillHubSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/SkillHubPanel.tsx'), 'utf8');
  assert.ok(
    skillHubSrc.includes("from '@/components/ui/semanticIcons'") && skillHubSrc.includes('<SkillVisualIcon'),
    'SkillHubPanel.tsx must render SkillVisualIcon from semanticIcons.tsx',
  );
  assert.equal(
    skillHubSrc.includes('categoryBadgeStyle'),
    false,
    'SkillHubPanel.tsx must not define or use rainbow categoryBadgeStyle',
  );
  assert.equal(
    /\btransition-all\b/.test(skillHubSrc),
    false,
    'SkillHubPanel.tsx must use scoped transitions instead of transition-all',
  );

  const memoryPopoverSrc = fs.readFileSync(path.join(webRoot, 'components/workspace/AgentMemoryPopover.tsx'), 'utf8');
  assert.equal(
    /\b(?:text|bg)-violet-/.test(memoryPopoverSrc),
    false,
    'AgentMemoryPopover.tsx must contain zero text-violet- or bg-violet- classes',
  );

  const taskShareSrc = fs.readFileSync(path.join(webRoot, 'components/share/TaskShareDialog.tsx'), 'utf8');
  assert.equal(
    /\b(?:text|bg)-violet-/.test(taskShareSrc),
    false,
    'TaskShareDialog.tsx must contain zero text-violet- or bg-violet- classes',
  );
});
