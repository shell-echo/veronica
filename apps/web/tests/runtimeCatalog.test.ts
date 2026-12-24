import { describe, it } from 'node:test';
import assert from 'node:assert/strict';
import {
  extractSafeFieldPath,
  mergeEntitledSkillsWithTenantSkills,
  tenantSkillEntryToWorkspaceSkill,
  type ActiveTenantSkillEntry,
} from '../lib/capabilities/runtimeCatalog.ts';
import type { WorkspaceSkill } from '../plugins/registry.ts';

function makeTenantSkill(resourceId: string, slashCommand: string): ActiveTenantSkillEntry {
  return {
    resource_id: resourceId,
    owner: 'tenant',
    state: 'active',
    generation: 2,
    revision_id: 'rev-1',
    digest: 'a'.repeat(64),
    provenance: {
      owner: 'tenant',
      source: 'tenant_capability_catalog',
      trust_tier: 'tenant_untrusted_guidance',
    },
    spec: {
      display_name: { en: 'Contract Review', 'zh-CN': '合同审查' },
      description: { en: 'Legal review', 'zh-CN': '法务审查' },
      category: 'governance',
      slash_command: slashCommand,
      methodology: 'Check clauses.',
      intent_keywords: ['contract'],
      starter_prompts: [{ en: 'Review NDA', 'zh-CN': '审查保密协议' }],
      intake_questions: [],
      required_tools: [],
      recommended_tools: [],
    },
    missing_dependencies: [],
    catalog_state: 'dependencies_satisfied',
  };
}

describe('runtimeCatalog', () => {
  it('extractSafeFieldPath blocks prototype traversal and reads nested scalars', () => {
    const payload = { summary: { risk_score: 85, ok: true }, label: 'high' };
    assert.equal(extractSafeFieldPath(payload, 'summary.risk_score'), 85);
    assert.equal(extractSafeFieldPath(payload, 'summary.ok'), true);
    assert.equal(extractSafeFieldPath(payload, 'label'), 'high');
    assert.equal(extractSafeFieldPath(payload, 'missing.key'), null);
    assert.equal(extractSafeFieldPath(payload, '__proto__.polluted'), null);
    assert.equal(extractSafeFieldPath(payload, 'constructor.prototype'), null);
    assert.equal(extractSafeFieldPath(payload, 'summary.constructor'), null);
  });

  it('converts active tenant skill preserving immutable server revision metadata', () => {
    const ws = tenantSkillEntryToWorkspaceSkill(makeTenantSkill('contract-review', '/contract'));
    assert.equal(ws.id, 'tenant:contract-review');
    assert.equal(ws.slashCommand, '/contract');
    assert.deepEqual(ws.tenantRuntime, {
      owner: 'tenant',
      resourceId: 'contract-review',
      revisionId: 'rev-1',
      digest: 'a'.repeat(64),
      trustTier: 'tenant_untrusted_guidance',
    });
  });

  it('merges tenant skills while fail-closed rejecting slash command collisions', () => {
    const systemSkill: WorkspaceSkill = {
      id: 'skill.template.brief',
      name: 'Brief',
      description: 'Executive brief',
      category: 'document',
      slashCommand: '/brief',
      intentKeywords: [],
    };
    const merged = mergeEntitledSkillsWithTenantSkills(
      [systemSkill],
      [
        makeTenantSkill('shadow-attempt', '/brief'),
        makeTenantSkill('contract-review', '/contract'),
        makeTenantSkill('dup-slash', '/contract'),
      ],
    );
    assert.deepEqual(
      merged.map((s) => s.id),
      ['skill.template.brief', 'tenant:contract-review'],
    );
  });
});
