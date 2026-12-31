import { EXTENSION_HITL_APPROVAL_TOOLS } from './extensions/policy.ts';

/**
 * Server-safe HITL tool approval policy shared between client UI (`studio.config.ts`)
 * and server-side BFF stream proxy (`server/api/stream/[...path]/route.ts`).
 *
 * Keeping this module free of React/client imports ensures standalone Node 26 BFF handlers
 * enforce the exact same fail-closed HITL gate as the Workspace UI.
 */
/**
 * Optional strict in-sandbox HITL tool tier for high-compliance enterprise deployments.
 * Enable via `STUDIO_HITL_APPROVAL_TOOLS=strict` or by listing individual tool names.
 */
export const STRICT_SANDBOX_HITL_TOOLS: readonly string[] = [
  'sandbox_exec',
  'sandbox_python',
  'sandbox_write_file',
  'sandbox_str_replace',
  'present_files',
];

/**
 * Default tiered HITL tool approval policy:
 * - Routine read-only research and in-sandbox analysis/file authoring execute smoothly
 *   within the isolated container boundary without a pre-flight modal.
 * - Mandatory HITL confirmation remains enforced on human remote takeover
 *   (`sandbox_takeover` / `computer/control` / `connections/{cid}/mode`),
 *   interactive web preview actions (`sandbox_web_preview_interact`), and
 *   high-risk governed B08 modules (`workspace_search_module`, `json_policy_eval_module`).
 */
export const DEFAULT_HITL_APPROVAL_TOOLS: readonly string[] = [
  'workspace_search_module',
  'json_policy_eval_module',
  'sandbox_takeover',
  'sandbox_web_preview_interact',
];

export const HITL_APPROVED_HEADER = 'x-studio-hitl-approved';

export function resolveHitlApprovalTools(envOverride?: string): string[] {
  const extraFromEnv: string[] = [];
  if (typeof envOverride === 'string' && envOverride.trim()) {
    for (const raw of envOverride.split(',')) {
      const token = raw.trim();
      if (!token) continue;
      if (token.toLowerCase() === 'strict') {
        extraFromEnv.push(...STRICT_SANDBOX_HITL_TOOLS);
      } else {
        extraFromEnv.push(token);
      }
    }
  }
  return Array.from(new Set([...DEFAULT_HITL_APPROVAL_TOOLS, ...EXTENSION_HITL_APPROVAL_TOOLS, ...extraFromEnv]));
}

export const SANDBOX_OPERATION_HITL_MAP: Readonly<Record<string, string>> = {
  'sandbox.exec': 'sandbox_exec',
  'sandbox.code.execute': 'sandbox_python',
  'sandbox.files.write': 'sandbox_write_file',
  'sandbox.files.replace': 'sandbox_str_replace',
  'sandbox.artifacts.present': 'present_files',
  'sandbox.capabilities.list': 'sandbox_list_capabilities',
  'sandbox.capability.attach': 'sandbox_ensure_capability',
  'sandbox.capability.attach_control': 'sandbox_takeover',
  'sandbox.takeover': 'sandbox_takeover',
  'sandbox.web_preview.interact': 'sandbox_web_preview_interact',
};

function normalizeAccessMode(raw: unknown): string {
  return typeof raw === 'string' ? raw.trim().toLowerCase() : '';
}

function isControlRequestBody(body: unknown): boolean {
  if (!body || typeof body !== 'object' || Array.isArray(body)) return false;
  const rec = body as Record<string, unknown>;
  return normalizeAccessMode(rec.access_mode) === 'control';
}

function resolveGatedIdentifier(
  raw: string,
  gatedSet: ReadonlySet<string>,
  args?: Record<string, unknown> | null,
): string | null {
  const key = raw.trim();
  if (!key) return null;
  if (
    (key === 'sandbox_ensure_capability' || key === 'sandbox.capability.attach') &&
    args &&
    normalizeAccessMode(args.access_mode) === 'control'
  ) {
    const escalated = resolveGatedIdentifier('sandbox.capability.attach_control', gatedSet);
    if (escalated) return escalated;
  }
  if (gatedSet.has(key)) return key;
  const mappedLegacy = SANDBOX_OPERATION_HITL_MAP[key];
  if (mappedLegacy && gatedSet.has(mappedLegacy)) return mappedLegacy;
  return null;
}

export const BUILTIN_SANDBOX_TOOL_NAMES: readonly string[] = [
  'sandbox_exec',
  'sandbox_python',
  'sandbox_list_files',
  'sandbox_glob',
  'sandbox_grep',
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
  'sandbox_verify_artifact',
  'present_files',
  'sandbox_list_capabilities',
  'sandbox_ensure_capability',
  'sandbox_browser_open',
  'sandbox_browser_snapshot',
  'sandbox_browser_action',
];

export const BUILTIN_PLANNER_TOOL_NAMES: readonly string[] = ['update_plan', 'spawn_subagent', 'ask_clarification'];

export const BUILTIN_MEMORY_TOOL_NAMES: readonly string[] = ['memory_search', 'memory_save', 'memory_delete'];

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
  if (body.enable_memory === true) {
    for (const name of BUILTIN_MEMORY_TOOL_NAMES) {
      if (gatedSet.has(name)) requested.add(name);
    }
  }
  if (Array.isArray(body.allowed_tools)) {
    for (const item of body.allowed_tools) {
      if (typeof item === 'string') {
        const matched = resolveGatedIdentifier(item, gatedSet);
        if (matched) requested.add(matched);
      }
    }
  }
  if (Array.isArray(body.allowed_operations)) {
    for (const item of body.allowed_operations) {
      if (typeof item === 'string') {
        const matched = resolveGatedIdentifier(item, gatedSet);
        if (matched) requested.add(matched);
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
        const opId =
          typeof rec.operation_id === 'string'
            ? rec.operation_id
            : typeof rec.x_veronica_operation_id === 'string'
              ? rec.x_veronica_operation_id
              : fnRec && typeof fnRec.operation_id === 'string'
                ? fnRec.operation_id
                : undefined;
        const rawArgs =
          rec.arguments && typeof rec.arguments === 'object' && !Array.isArray(rec.arguments)
            ? (rec.arguments as Record<string, unknown>)
            : rec.args && typeof rec.args === 'object' && !Array.isArray(rec.args)
              ? (rec.args as Record<string, unknown>)
              : fnRec && fnRec.arguments && typeof fnRec.arguments === 'object' && !Array.isArray(fnRec.arguments)
                ? (fnRec.arguments as Record<string, unknown>)
                : null;
        for (const candidate of [directName, fnName, opId]) {
          if (candidate) {
            const matched = resolveGatedIdentifier(candidate, gatedSet, rawArgs);
            if (matched) requested.add(matched);
          }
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
  const upperMethod = method.toUpperCase();
  if (upperMethod !== 'POST' && upperMethod !== 'PATCH') return [];
  const gatedSet = new Set(gatedTools);
  if (gatedSet.size === 0) return [];

  // Direct computer live connection mode switch: POST/PATCH /agent/sessions/{sid}/computer/connections/{cid}/mode
  if (
    segments.length === 7 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    segments[3] === 'computer' &&
    segments[4] === 'connections' &&
    segments[6] === 'mode' &&
    body &&
    typeof body === 'object' &&
    !Array.isArray(body) &&
    (isControlRequestBody(body) ||
      (body as Record<string, unknown>).takeover === true)
  ) {
    const matched = resolveGatedIdentifier('sandbox.takeover', gatedSet);
    return matched ? [matched] : [];
  }

  if (upperMethod !== 'POST') return [];

  // Direct B08 module invocation: /modules/{module_dir}/invoke
  if (segments.length === 3 && segments[0] === 'modules' && segments[2] === 'invoke') {
    const matched = resolveGatedIdentifier(segments[1], gatedSet);
    return matched ? [matched] : [];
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
      const toolArgs =
        params && params.arguments && typeof params.arguments === 'object' && !Array.isArray(params.arguments)
          ? (params.arguments as Record<string, unknown>)
          : null;
      const matched = resolveGatedIdentifier(toolName, gatedSet, toolArgs);
      if (matched) {
        requested.add(matched);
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
    const matched = resolveGatedIdentifier('sandbox.exec', gatedSet);
    return matched ? [matched] : [];
  }

  if (segments[0] === 'agent' && segments[1] === 'sessions' && segments[3] === 'uploads') {
    const matched = resolveGatedIdentifier('sandbox.files.write', gatedSet);
    return matched ? [matched] : [];
  }

  // Direct sandbox file write: /agent/sessions/{sid}/sandbox/files
  if (
    segments.length === 5 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    segments[3] === 'sandbox' &&
    segments[4] === 'files'
  ) {
    const matched = resolveGatedIdentifier('sandbox.files.write', gatedSet);
    return matched ? [matched] : [];
  }

  // Direct sandbox control-mode attach: POST /agent/sessions/{sid}/sandbox/capabilities/{cap}/ensure (access_mode === 'control')
  if (
    segments.length === 7 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    segments[3] === 'sandbox' &&
    segments[4] === 'capabilities' &&
    segments[6] === 'ensure' &&
    isControlRequestBody(body)
  ) {
    const matched = resolveGatedIdentifier('sandbox.capability.attach_control', gatedSet);
    return matched ? [matched] : [];
  }

  // Direct sandbox control-mode slot grant: POST /agent/sessions/{sid}/sandbox/grants (access_mode === 'control')
  if (
    segments.length === 5 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    segments[3] === 'sandbox' &&
    segments[4] === 'grants' &&
    isControlRequestBody(body)
  ) {
    const matched = resolveGatedIdentifier('sandbox.takeover', gatedSet);
    return matched ? [matched] : [];
  }

  // Direct computer live takeover: /agent/sessions/{sid}/computer/connections (access_mode === 'control' or takeover === true)
  if (
    segments.length === 5 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    segments[3] === 'computer' &&
    segments[4] === 'connections' &&
    body &&
    typeof body === 'object' &&
    !Array.isArray(body) &&
    (isControlRequestBody(body) ||
      (body as Record<string, unknown>).takeover === true)
  ) {
    const matched = resolveGatedIdentifier('sandbox.takeover', gatedSet);
    return matched ? [matched] : [];
  }

  // Direct computer control lease acquisition: POST /agent/sessions/{sid}/computer/control
  // Note: 30s renewal (`.../computer/control/{lid}/renew`, length 7) is intentionally NOT gated here.
  if (
    segments.length === 5 &&
    segments[0] === 'agent' &&
    segments[1] === 'sessions' &&
    segments[3] === 'computer' &&
    segments[4] === 'control'
  ) {
    const matched = resolveGatedIdentifier('sandbox.takeover', gatedSet);
    return matched ? [matched] : [];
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
