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
  'sandbox_str_replace',
  'present_files',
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
  'sandbox_read_tool_result',
  'activate_skill',
  'web_search',
  'web_fetch',
  'ask_clarification',
  'artifact_lookup',
  'sandbox_view_image',
  'sandbox_write_file',
  'sandbox_str_replace',
  'present_files',
  'sandbox_ensure_capability',
  'sandbox_browser_open',
  'sandbox_browser_snapshot',
  'sandbox_browser_action',
];

export const BUILTIN_PLANNER_TOOL_NAMES: readonly string[] = ['update_plan', 'spawn_subagent', 'ask_clarification'];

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

/**
 * Evaluates server-side HITL approval requirements for non-streaming tenant BFF POST routes
 * so callers cannot bypass HITL by switching from `/api/stream/...` to `/api/tenant/...`.
 */
export function findGatedToolsForTenantRoute(
  method: string,
  segments: readonly string[],
  body: unknown,
  gatedTools: readonly string[] = DEFAULT_HITL_APPROVAL_TOOLS,
): string[] {
  if (method.toUpperCase() !== 'POST') return [];
  const gatedSet = new Set(gatedTools);
  if (gatedSet.size === 0) return [];

  // Direct B08 module invocation: /modules/{module_dir}/invoke
  if (segments.length === 3 && segments[0] === 'modules' && segments[2] === 'invoke') {
    return gatedSet.has(segments[1]) ? [segments[1]] : [];
  }

  // Tenant MCP JSON-RPC endpoint: /mcp (single request or JSON-RPC batch array)
  if (segments.length === 1 && segments[0] === 'mcp') {
    const items = Array.isArray(body) ? body : body && typeof body === 'object' ? [body] : [];
    const requested = new Set<string>();
    for (const item of items) {
      if (!item || typeof item !== 'object' || Array.isArray(item)) continue;
      const rec = item as Record<string, unknown>;
      if (rec.method !== 'tools/call') continue;
      const params = rec.params && typeof rec.params === 'object' ? (rec.params as Record<string, unknown>) : null;
      const toolName = params && typeof params.name === 'string' ? params.name.trim() : '';
      if (toolName && gatedSet.has(toolName)) {
        requested.add(toolName);
      }
    }
    return Array.from(requested);
  }

  // Direct sandbox exec: /agent/sessions/{sid}/sandbox/exec
  if (
    segments.length === 5 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    segments[3] === 'sandbox' &&
    segments[4] === 'exec'
  ) {
    return gatedSet.has('sandbox_exec') ? ['sandbox_exec'] : [];
  }

  if (segments[0] === 'agent' && segments[1] === 'sessions' && segments[3] === 'uploads') {
    return gatedSet.has('sandbox_write_file') ? ['sandbox_write_file'] : [];
  }

  // Direct sandbox file write: /agent/sessions/{sid}/sandbox/files
  if (
    segments.length === 5 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    segments[3] === 'sandbox' &&
    segments[4] === 'files'
  ) {
    return gatedSet.has('sandbox_write_file') ? ['sandbox_write_file'] : [];
  }

  // Agent turns (sync, stream, and legacy tool-turns) & OpenAI proxy routes
  const isTurnOrOpenAi =
    (segments.length === 2 && segments[0] === 'agent' && (segments[1] === 'tool-turns' || segments[1] === 'turns')) ||
    (segments.length === 4 && segments[0] === 'agent' && segments[1] === 'sessions' && segments[3] === 'turns') ||
    (segments.length === 5 &&
      segments[0] === 'agent' &&
      segments[1] === 'sessions' &&
      segments[3] === 'turns' &&
      segments[4] === 'stream') ||
    (segments.length === 4 && segments[0] === 'openai' && segments[1] === 'v1' && segments[2] === 'chat' && segments[3] === 'completions') ||
    (segments.length === 3 && segments[0] === 'openai' && segments[1] === 'v1' && segments[2] === 'responses');
  if (isTurnOrOpenAi && body && typeof body === 'object' && !Array.isArray(body)) {
    return findGatedToolsInPayload(body as Record<string, unknown>, gatedTools);
  }
  return [];
}
