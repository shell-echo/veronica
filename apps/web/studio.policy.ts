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
];

export const HITL_APPROVED_HEADER = 'x-studio-hitl-approved';

export function resolveHitlApprovalTools(envOverride?: string): string[] {
  if (typeof envOverride === 'string' && envOverride.trim()) {
    return envOverride
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
  }
  return [...DEFAULT_HITL_APPROVAL_TOOLS];
}

export function findGatedToolsInPayload(
  body: Record<string, unknown>,
  gatedTools: readonly string[] = DEFAULT_HITL_APPROVAL_TOOLS,
): string[] {
  const gatedSet = new Set(gatedTools);
  if (gatedSet.size === 0) return [];
  const requested = new Set<string>();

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
