import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { describe, it } from 'node:test';
import { enMessages } from '../lib/i18n/en.ts';
import { zhCnMessages } from '../lib/i18n/zh-CN.ts';
import { DEFAULT_DEV_PERSONAS } from '../server/auth/LocalDevAuthProvider.ts';

const webRoot = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const repoRoot = path.resolve(webRoot, '..', '..');

const INTERNAL_JARGON_RE =
  /\b(?:BP0[1-9](?:R\d+)?|B0[78]|CT\d{2,3}|Track[- ]?2|CAP-\d{2}|Wave\s*\d+[A-Za-z]?|P[0-2]-\d{2}|Tier-[12])\b/i;
const INTERNAL_JARGON_GLOBAL_RE = new RegExp(INTERNAL_JARGON_RE.source, 'gi');

function readWebFile(relPath: string): string {
  return fs.readFileSync(path.join(webRoot, relPath), 'utf8');
}

/**
 * Strip JS/TS/JSX comments (`//`, `/* ... *\/`, `{/* ... *\/}`) while preserving
 * line numbers and never letting apostrophes inside JSX text swallow subsequent lines.
 */
function stripCodeComments(source: string): string {
  const preserveNewlines = (match: string) => match.replace(/[^\n]/g, ' ');
  // 1. JSX comments `{/* ... */}`
  let out = source.replace(/\{\/\*[\s\S]*?\*\/\}/g, preserveNewlines);
  // 2. Block / JSDoc comments starting at line start or after whitespace
  out = out.replace(/(^|[ \t])\/\*[\s\S]*?\*\//gm, (m, lead: string) => lead + preserveNewlines(m.slice(lead.length)));
  // 3. Per-line `//` comments (scoped per line so JSX apostrophes never leak across lines)
  return out
    .split(/\r?\n/)
    .map((line) => {
      if (/^\s*\/\//.test(line)) return '';
      let quote: "'" | '"' | '`' | null = null;
      for (let i = 0; i < line.length; i += 1) {
        const ch = line[i];
        if (quote) {
          if (ch === '\\') {
            i += 1;
            continue;
          }
          if (ch === quote) quote = null;
          continue;
        }
        if (ch === "'" || ch === '"' || ch === '`') {
          quote = ch;
          continue;
        }
        if (ch === '/' && line[i + 1] === '/' && line[i - 1] !== ':') {
          return line.slice(0, i);
        }
      }
      return line;
    })
    .join('\n');
}

function findJargonMatches(text: string): Array<{ line: number; match: string; snippet: string }> {
  const hits: Array<{ line: number; match: string; snippet: string }> = [];
  const lines = text.split(/\r?\n/);
  for (let idx = 0; idx < lines.length; idx += 1) {
    const lineText = lines[idx];
    const matches = lineText.match(INTERNAL_JARGON_GLOBAL_RE);
    if (matches) {
      for (const m of matches) {
        hits.push({ line: idx + 1, match: m, snippet: lineText.trim().slice(0, 140) });
      }
    }
  }
  return hits;
}

function collectTsxFiles(dirRelPath: string): string[] {
  const absDir = path.join(webRoot, dirRelPath);
  assert.ok(fs.existsSync(absDir), `Expected UI directory to exist: ${dirRelPath}`);
  const results: string[] = [];
  const walk = (curAbs: string, curRel: string) => {
    for (const entry of fs.readdirSync(curAbs, { withFileTypes: true })) {
      if (entry.name === 'node_modules' || entry.name === 'dist' || entry.name === '.next') {
        continue;
      }
      const nextAbs = path.join(curAbs, entry.name);
      const nextRel = path.posix.join(curRel, entry.name);
      if (entry.isDirectory()) {
        walk(nextAbs, nextRel);
      } else if (entry.isFile() && entry.name.endsWith('.tsx')) {
        results.push(nextRel);
      }
    }
  };
  walk(absDir, dirRelPath);
  return results.sort();
}

describe('UI copy hygiene (human-readable strings, zero internal jargon)', () => {
  it('en.ts and zh-CN.ts i18n message values contain zero internal blueprint/contract/remediation jargon', () => {
    const violations: string[] = [];

    for (const [locale, catalog] of [
      ['en', enMessages],
      ['zh-CN', zhCnMessages],
    ] as const) {
      for (const [key, value] of Object.entries(catalog)) {
        const m = value.match(INTERNAL_JARGON_RE);
        if (m) {
          violations.push(`${locale}[${key}] matched "${m[0]}": ${value}`);
        }
      }
    }

    assert.deepEqual(
      violations,
      [],
      `Found internal jargon in i18n values:\n${violations.join('\n')}`,
    );

    // Ensure existing key contracts remain intact (never rename keys like workspace.b08Tools)
    assert.ok('workspace.b08Tools' in enMessages);
    assert.ok('workspace.b08Tools' in zhCnMessages);
    assert.deepEqual(
      Object.keys(zhCnMessages).sort(),
      Object.keys(enMessages).sort(),
      'en.ts and zh-CN.ts must maintain identical i18n key sets',
    );
  });

  it('LocalDevAuthProvider persona labels, descriptions, and badges contain zero internal jargon', () => {
    const violations: string[] = [];
    for (const persona of DEFAULT_DEV_PERSONAS) {
      for (const [field, value] of [
        ['label', persona.label],
        ['description', persona.description],
        ['badge', persona.badge ?? ''],
      ] as const) {
        const m = value.match(INTERNAL_JARGON_RE);
        if (m) {
          violations.push(`persona(${persona.id}).${field} matched "${m[0]}": ${value}`);
        }
      }
    }
    assert.deepEqual(violations, [], `Internal jargon found in dev personas:\n${violations.join('\n')}`);
  });

  it('UI components and plugins contain zero internal jargon in user-visible copy', () => {
    const allowWireByFile: Record<string, RegExp[]> = {
      // Wire error code matching must stay intact while user-visible copy never displays BP03R3/BP03R2
      'components/share/TaskShareDialog.tsx': [/errCode\.includes\('share-item-bp03r3-blocked'\)/g],
      // Stable test selector must stay intact; never user-visible text
      'components/workspace/CompilerOnlyScriptlessFrame.tsx': [/data-testid="track2-scriptless-blocked"/g],
    };

    const allUiTsxFiles = [
      ...collectTsxFiles('components'),
      ...collectTsxFiles('plugins'),
      ...collectTsxFiles('spa'),
      ...collectTsxFiles('templates'),
    ];
    for (const mustExist of [
      'components/admin/PreviewPolicyCard.tsx',
      'components/preview/AnnotationsDrawer.tsx',
      'components/preview/PreviewHost.tsx',
      'components/share/TaskShareDialog.tsx',
      'components/workspace/WorkspaceClient.tsx',
      'plugins/wechat/WeChatSmilPreview.tsx',
      'plugins/xiaohongshu/XiaohongshuNoteStudio.tsx',
      'plugins/builtins.tsx',
      'spa/studio/App.tsx',
      'spa/control-plane/App.tsx',
      'spa/public-surfaces/App.tsx',
      'templates/minimal-app/src/App.tsx',
    ]) {
      assert.ok(allUiTsxFiles.includes(mustExist), `Expected ${mustExist} to be scanned`);
    }

    const violations: string[] = [];
    for (const relPath of allUiTsxFiles) {
      let stripped = stripCodeComments(readWebFile(relPath));
      for (const allowRe of allowWireByFile[relPath] ?? []) {
        stripped = stripped.replace(allowRe, '');
      }
      for (const hit of findJargonMatches(stripped)) {
        violations.push(`${relPath}:${hit.line} matched "${hit.match}" -> ${hit.snippet}`);
      }
    }

    assert.deepEqual(
      violations,
      [],
      `Found internal jargon in user-facing UI code:\n${violations.join('\n')}`,
    );

    // Ensure creative plugin studios do not leak raw revision/rulepack version strings (e.g. `已提交 v1`, `v2026.12.30`)
    for (const studioRel of [
      'plugins/wechat/WeChatArticleStudio.tsx',
      'plugins/xiaohongshu/XiaohongshuNoteStudio.tsx',
    ]) {
      const studioSrc = stripCodeComments(readWebFile(studioRel));
      assert.doesNotMatch(
        studioSrc,
        /已提交\s*v\$\{|`v\$\{effectiveAst\.revision\}`|`v\$\{report\.rulepack\.version\}`/,
        `${studioRel} must not display raw revision/rulepack version prefixes to end users`,
      );
    }

    // Ensure preserved wire code and policy symbol names were NOT broken
    const shareSrc = readWebFile('components/share/TaskShareDialog.tsx');
    assert.ok(
      shareSrc.includes("errCode.includes('share-item-bp03r3-blocked')"),
      'TaskShareDialog.tsx must preserve wire error code matching for share-item-bp03r3-blocked',
    );
    const wechatSrc = readWebFile('plugins/wechat/WeChatSmilPreview.tsx');
    assert.ok(
      wechatSrc.includes('WECHAT_TRACK2_POLICY'),
      'WeChatSmilPreview.tsx must preserve exported policy symbol WECHAT_TRACK2_POLICY',
    );
  });

  it('built-in zero-CDN /ui workbench rendered HTML contains zero internal jargon', () => {
    const pyPath = path.join(repoRoot, 'src', 'veronica', 'workbench_ui.py');
    const pySrc = fs.readFileSync(pyPath, 'utf8');
    const htmlMatch = pySrc.match(/_WORKBENCH_HTML\s*=\s*"""([\s\S]*?)"""/);
    assert.ok(htmlMatch, 'Expected _WORKBENCH_HTML triple-quoted string in src/veronica/workbench_ui.py');

    const renderedHtml = htmlMatch[1];
    assert.ok(renderedHtml.startsWith('<!DOCTYPE html>'), '_WORKBENCH_HTML must start with <!DOCTYPE html>');

    const hits = findJargonMatches(renderedHtml);
    assert.deepEqual(
      hits,
      [],
      `Found internal jargon in rendered /ui workbench HTML:\n${hits
        .map((h) => `HTML line ${h.line} matched "${h.match}" -> ${h.snippet}`)
        .join('\n')}`,
    );
  });

  it('CapabilityHubClient and CapabilityDetailDialog humanize raw backend capability tags (b08_module, mcp_projection, governed)', () => {
    const hubSrc = readWebFile('components/capabilities/CapabilityHubClient.tsx');
    const detailSrc = readWebFile('components/capabilities/CapabilityDetailDialog.tsx');

    // Verify humanizer function maps raw backend tags to clean i18n copy
    assert.match(detailSrc, /export function formatCapabilityTag\(/);
    assert.match(detailSrc, /case\s+'b08_module':\s*return\s+t\('capabilities\.tag\.governedModule'\);/);
    assert.match(detailSrc, /case\s+'mcp_projection':\s*return\s+t\('capabilities\.tag\.mcpProjection'\);/);
    assert.match(detailSrc, /case\s+'governed':\s*return\s+t\('capabilities\.tag\.governed'\);/);
    assert.match(
      detailSrc,
      /case\s+'backend_skill_package_revision':\s*return\s+t\('capabilities\.tag\.backendSkillPackage'\);/,
    );

    // Verify the humanized i18n labels themselves never contain raw b08_module or internal jargon
    for (const tagKey of [
      'capabilities.tag.governedModule',
      'capabilities.tag.mcpProjection',
      'capabilities.tag.governed',
      'capabilities.tag.backendSkillPackage',
    ] as const) {
      for (const catalog of [enMessages, zhCnMessages] as const) {
        const val = catalog[tagKey];
        assert.ok(val.trim().length > 0, `Missing label for ${tagKey}`);
        assert.doesNotMatch(val, /b08_module|mcp_projection/i);
        assert.doesNotMatch(val, INTERNAL_JARGON_RE);
      }
    }

    // Verify CapabilityHubClient formats exposure_channels, risk_tier, and source_kind via formatCapabilityTag
    assert.match(hubSrc, /formatCapabilityTag\(ch,\s*t\)/);
    assert.match(hubSrc, /formatCapabilityTag\(tool\.risk_tier,\s*t\)/);
    assert.match(hubSrc, /formatCapabilityTag\(pkg\.source_kind,\s*t\)/);
    assert.doesNotMatch(
      hubSrc,
      /<Badge[^>]*>\s*\{ch\}\s*<\/Badge>/,
      'CapabilityHubClient must never render raw exposure_channel tag {ch} directly',
    );
    assert.doesNotMatch(
      hubSrc,
      /<Badge[^>]*>\s*\{tool\.risk_tier\}\s*<\/Badge>/,
      'CapabilityHubClient must never render raw {tool.risk_tier} directly',
    );

    // Verify CapabilityDetailDialog formats source_kind, risk_tier, and exposure_channels via formatCapabilityTag
    assert.match(detailSrc, /formatCapabilityTag\(selected\.item\.source_kind,\s*t\)/);
    assert.match(detailSrc, /formatCapabilityTag\(selected\.item\.risk_tier,\s*t\)/);
    assert.match(detailSrc, /formatCapabilityTag\(ch,\s*t\)/);
    assert.doesNotMatch(
      detailSrc,
      /<Badge[^>]*>\s*\{ch\}\s*<\/Badge>/,
      'CapabilityDetailDialog must never render raw exposure_channel tag {ch} directly',
    );
  });
});
