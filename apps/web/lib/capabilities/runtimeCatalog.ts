import type {
  LocalizedText,
  SkillCategory,
  SkillIntakeQuestion,
  WorkspaceSkill,
} from '../../plugins/registry.ts';

export type TenantCapabilityKind = 'skill' | 'extension';
export type TenantCapabilityState = 'draft' | 'active' | 'disabled' | 'archived';

export interface CapabilityProvenanceDoc {
  owner: 'system' | 'tenant';
  source: string;
  trust_tier: string;
}

export interface TenantSkillSpec {
  schema?: string;
  display_name: { en: string; 'zh-CN': string };
  description: { en: string; 'zh-CN': string };
  category: SkillCategory;
  slash_command: string;
  methodology: string;
  output_hint?: string;
  intent_keywords: string[];
  starter_prompts: Array<{ en: string; 'zh-CN': string }>;
  intake_questions: Array<{
    id: string;
    label: { en: string; 'zh-CN': string };
    multi_select?: boolean;
    options: Array<{
      value: string;
      label: { en: string; 'zh-CN': string };
    }>;
  }>;
  follow_up_suggestions?: Array<{ en: string; 'zh-CN': string }>;
  required_tools: string[];
  recommended_tools: string[];
  routing_hint?: {
    task_tag?: string;
    prefer_auto_route?: boolean;
  };
}

export type DeclarativeBlock =
  | {
      type: 'status_banner';
      tone: 'info' | 'success' | 'warning';
      text: { en: string; 'zh-CN': string };
    }
  | {
      type: 'markdown_note';
      title?: { en: string; 'zh-CN': string };
      body: { en: string; 'zh-CN': string };
    }
  | {
      type: 'checklist';
      title?: { en: string; 'zh-CN': string };
      items: Array<{ en: string; 'zh-CN': string }>;
    }
  | {
      type: 'metric_grid';
      items: Array<{
        label: { en: string; 'zh-CN': string };
        field_path: string;
        format: 'text' | 'number' | 'percent' | 'badge';
      }>;
    }
  | {
      type: 'key_value';
      title?: { en: string; 'zh-CN': string };
      fields: Array<{
        label: { en: string; 'zh-CN': string };
        field_path: string;
      }>;
    };

export interface DeclarativeExtensionSpec {
  schema?: string;
  extension_mode: 'declarative';
  display_name: { en: string; 'zh-CN': string };
  description: { en: string; 'zh-CN': string };
  surface: 'tool_result_card' | 'inspector_panel';
  placement: 'primary' | 'overflow';
  target_tool_names: string[];
  match_skill_categories: SkillCategory[];
  view_spec: {
    title: { en: string; 'zh-CN': string };
    subtitle?: { en: string; 'zh-CN': string };
    accent: 'neutral' | 'indigo' | 'emerald' | 'amber' | 'rose';
    blocks: DeclarativeBlock[];
  };
}

export interface CapabilityDefinitionDoc {
  kind: TenantCapabilityKind;
  owner: 'tenant';
  tenant_id: string;
  resource_id: string;
  state: TenantCapabilityState;
  generation: number;
  active_revision_id: string | null;
  latest_revision_id: string;
  slash_command: string | null;
  created_by: string;
  created_at: number;
  updated_by: string;
  updated_at: number;
  reason: string;
}

export interface CapabilityRevisionDoc<TSpec = Record<string, unknown>> {
  revision_id: string;
  revision_number: number;
  digest: string;
  spec: TSpec;
  provenance: CapabilityProvenanceDoc;
  created_by: string;
  created_at: number;
  change_note: string;
}

export interface TenantCapabilityDefinitionItem<TSpec = Record<string, unknown>> {
  definition: CapabilityDefinitionDoc;
  latest_revision: CapabilityRevisionDoc<TSpec> | null;
  active_revision: CapabilityRevisionDoc<TSpec> | null;
}

export interface TenantCapabilityDefinitionsResponse {
  tenant_id: string;
  can_manage: boolean;
  ceilings: {
    allow_tenant_custom_skills: boolean;
    max_tenant_custom_skills: number;
    allow_tenant_custom_extensions: boolean;
    max_tenant_custom_extensions: number;
  };
  definitions: TenantCapabilityDefinitionItem[];
}

export interface ActiveTenantSkillEntry {
  resource_id: string;
  owner: 'tenant';
  state: 'active';
  generation: number;
  revision_id: string;
  digest: string;
  provenance: CapabilityProvenanceDoc;
  spec: TenantSkillSpec;
  missing_dependencies: string[];
  catalog_state: 'dependencies_satisfied' | 'requires_config_or_approval';
}

export interface ActiveTenantExtensionEntry {
  resource_id: string;
  owner: 'tenant';
  state: 'active';
  generation: number;
  revision_id: string;
  digest: string;
  provenance: CapabilityProvenanceDoc;
  spec: DeclarativeExtensionSpec;
  catalog_state: 'dependencies_satisfied';
}

export interface TenantSkillInvocationPayload {
  owner: 'tenant';
  resource_id: string;
  revision_id: string;
  digest: string;
  answers?: Record<string, string[]>;
  locale?: string;
  custom_note?: string;
}

const FORBIDDEN_PATH_SEGMENTS = new Set(['__proto__', 'constructor', 'prototype']);
const SAFE_FIELD_PATH_RE = /^[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+){0,5}$/;

/**
 * Safely extract a dotted scalar value from an untrusted tool payload without
 * ever traversing prototype chain keys (`__proto__`, `constructor`, `prototype`).
 */
export function extractSafeFieldPath(payload: unknown, fieldPath: string): string | number | boolean | null {
  if (!SAFE_FIELD_PATH_RE.test(fieldPath)) return null;
  const parts = fieldPath.split('.');
  let cursor: unknown = payload;
  for (const part of parts) {
    if (FORBIDDEN_PATH_SEGMENTS.has(part)) return null;
    if (cursor === null || typeof cursor !== 'object' || Array.isArray(cursor)) return null;
    if (!Object.prototype.hasOwnProperty.call(cursor, part)) return null;
    cursor = (cursor as Record<string, unknown>)[part];
  }
  if (typeof cursor === 'string' || typeof cursor === 'number' || typeof cursor === 'boolean') {
    return cursor;
  }
  return null;
}

/**
 * Convert an active server-published tenant skill entry into a `WorkspaceSkill` for unified
 * Workspace discovery (Launchpad, `/` slash palette, intake panel) while preserving its
 * immutable server revision identity for server-side prompt assembly.
 */
export function tenantSkillEntryToWorkspaceSkill(entry: ActiveTenantSkillEntry): WorkspaceSkill {
  const spec = entry.spec;
  const intakeQuestions: SkillIntakeQuestion[] = (spec.intake_questions ?? []).map((q) => ({
    id: q.id,
    label: q.label as LocalizedText,
    multiSelect: Boolean(q.multi_select),
    options: (q.options ?? []).map((o) => ({
      value: o.value,
      label: o.label as LocalizedText,
    })),
  }));

  return {
    id: `tenant:${entry.resource_id}`,
    pluginId: 'tenant-capability-catalog',
    name: spec.display_name,
    description: spec.description,
    category: spec.category,
    slashCommand: spec.slash_command,
    intentKeywords: spec.intent_keywords ?? [],
    routingHint: spec.routing_hint
      ? {
          taskTag: spec.routing_hint.task_tag,
          preferAutoRoute: spec.routing_hint.prefer_auto_route,
        }
      : undefined,
    recommendedTools: spec.recommended_tools ?? [],
    starterPrompts: spec.starter_prompts ?? [],
    intakeQuestions,
    followUpSuggestions: spec.follow_up_suggestions ?? [],
    outputHint: spec.output_hint || undefined,
    tenantRuntime: {
      owner: 'tenant',
      resourceId: entry.resource_id,
      revisionId: entry.revision_id,
      digest: entry.digest,
      trustTier: entry.provenance?.trust_tier || 'tenant_untrusted_guidance',
    },
  };
}

/**
 * Merge static system skills with active tenant skills, rejecting any slash command collision
 * fail-closed so tenant skills can never shadow system slash commands or each other.
 */
export function mergeEntitledSkillsWithTenantSkills(
  systemSkills: readonly WorkspaceSkill[],
  tenantEntries: readonly ActiveTenantSkillEntry[],
): WorkspaceSkill[] {
  const reservedSlash = new Set(systemSkills.map((s) => s.slashCommand.toLowerCase()));
  const seenIds = new Set(systemSkills.map((s) => s.id));
  const merged: WorkspaceSkill[] = [...systemSkills];
  for (const entry of tenantEntries) {
    const ws = tenantSkillEntryToWorkspaceSkill(entry);
    const slash = ws.slashCommand.toLowerCase();
    if (reservedSlash.has(slash) || seenIds.has(ws.id)) {
      continue;
    }
    reservedSlash.add(slash);
    seenIds.add(ws.id);
    merged.push(ws);
  }
  return merged;
}
