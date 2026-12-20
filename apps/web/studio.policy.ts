import { EXTENSION_HITL_APPROVAL_TOOLS } from './extensions/policy.ts';

/**
 * Server-safe HITL tool approval policy shared between client UI (`studio.config.ts`)
 * and server-side BFF stream proxy (`app/api/stream/[...path]/route.ts`).
 *
 * Keeping this module free of React/client imports ensures Next.js route handlers
 * enforce the exact same fail-closed HITL gate as the Workspace UI.
 */
export const DEFAULT_HITL_APPROVAL_TOOLS: readonly string[] = [
  'workspace_search_module',
  'json_policy_eval_module',
  'sandbox_exec',
  'sandbox_python',
  'sandbox_write_file',
];

export const HITL_APPROVED_HEADER = 'x-studio-hitl-approved';

export function resolveHitlApprovalTools(envOverride?: string): string[] {
  const extraFromEnv =
    typeof envOverride === 'string' && envOverride.trim()
      ? envOverride
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean)
      : [];
  return Array.from(new Set([...DEFAULT_HITL_APPROVAL_TOOLS, ...EXTENSION_HITL_APPROVAL_TOOLS, ...extraFromEnv]));
}

export const BUILTIN_SANDBOX_TOOL_NAMES: readonly string[] = [
  'sandbox_exec',
  'sandbox_python',
  'sandbox_list_files',
  'sandbox_read_file',
  'sandbox_write_file',
  'sandbox_ensure_capability',
];

export const BUILTIN_PLANNER_TOOL_NAMES: readonly string[] = ['update_plan'];

export function findGatedToolsInPayload(
  body: Record<string, unknown>,
  gatedTools: readonly string[] = DEFAULT_HITL_APPROVAL_TOOLS,
): string[] {
  const gatedSet = new Set(gatedTools);
  if (gatedSet.size === 0) return [];
  const requested = new Set<string>();

  if (body.enable_sandbox_tools === true) {
    for (const name of BUILTIN_SANDBOX_TOOL_NAMES) {
      if (gatedSet.has(name)) requested.add(name);
    }
  }
  if (body.enable_planner === true) {
    for (const name of BUILTIN_PLANNER_TOOL_NAMES) {
      if (gatedSet.has(name)) requested.add(name);
    }
  }
  if (Array.isArray(body.allowed_tools)) {
    for (const item of body.allowed_tools) {
      if (typeof item === 'string' && gatedSet.has(item)) {
        requested.add(item);
      }
    }
  }
  if (Array.isArray(body.tools)) {
    for (const item of body.tools) {
      if (item && typeof item === 'object') {
        const rec = item as Record<string, unknown>;
        const directName = typeof rec.name === 'string' ? rec.name : undefined;
        const fnRec = rec.function && typeof rec.function === 'object' ? (rec.function as Record<string, unknown>) : null;
        const fnName = fnRec && typeof fnRec.name === 'string' ? fnRec.name : undefined;
        const name = directName ?? fnName;
        if (name && gatedSet.has(name)) {
          requested.add(name);
        }
      }
    }
  }
  return Array.from(requested);
}
