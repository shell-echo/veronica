# Extensible Workspace Plugins & Security Sandbox Guide

Veronica provides a governed enterprise agent harness where domain capabilities and custom workflows plug into `/workspace` through a declarative **Plugin / Skill Protocol**, while isolated execution runs inside **`shell-echo/sandbox`** as the default security sandbox.

---

## 1. Authoring a `StudioPlugin` Vertical Plugin

All downstream Web Studio plugins should be placed under `apps/web/extensions/` and registered in `apps/web/extensions/index.ts` via `defineStudioExtension(...)` (composed automatically by `apps/web/studio.config.ts` using `applyStudioExtension(...)` from `apps/web/plugins/registry.ts`). See the [Business Secondary Development & Upstream Upgrade Specification](BUSINESS_DEVELOPMENT_GUIDE.md) for zero-conflict upstream upgrade rules, `/ext/<slug>` custom pages, server-enforced HITL policy extensions, and `VERONICA_EXTRA_MODULES_DIR`. Every plugin is validated fail-closed at startup:

- Plugin IDs, skill IDs, renderer IDs, and panel IDs must match `^[a-z0-9][a-z0-9._-]{0,63}$` and be globally unique.
- Slash commands must match `^/[a-z0-9][a-z0-9_-]{0,31}$` and be globally unique.
- Plugin navigation entries and custom right-rail `workspacePanels` **must** declare a `permission` key (fail-closed RBAC).

### Minimal Vertical Plugin Example

```tsx
import type { StudioPlugin } from '@/plugins/registry';

export const myVerticalPlugin: StudioPlugin = {
  id: 'plugin.my-vertical',
  name: 'My Vertical Studio',
  skills: [
    {
      id: 'skill.my.workflow',
      name: { en: 'My Workflow', 'zh-CN': '我的业务技能' },
      description: { en: 'Structured domain assistant.', 'zh-CN': '面向特定业务的受治理智能体技能。' },
      category: 'custom',
      slashCommand: '/myflow',
      intentKeywords: ['myflow', '业务关键词'],
      routingHint: { taskTag: 'deep_analysis', preferAutoRoute: true },
      requiredSandboxCapabilities: ['coding'],
      starterPrompts: [
        { en: 'Draft a structured plan...', 'zh-CN': '帮我生成一份结构化方案…' },
      ],
      intakeQuestions: [
        {
          id: 'audience',
          label: { en: 'Audience', 'zh-CN': '目标受众' },
          options: [
            { value: 'executive', label: { en: 'Executive', 'zh-CN': '决策层' } },
            { value: 'engineer', label: { en: 'Engineering', 'zh-CN': '工程团队' } },
          ],
        },
      ],
      followUpSuggestions: [
        { en: 'Refine tone and structure', 'zh-CN': '优化语气与结构层次' },
      ],
      outputHint: 'Output a fenced ```my-artifact JSON block plus an optional ```veronica-followup JSON block.',
    },
  ],
  artifactRenderers: [
    {
      id: 'renderer.my-artifact',
      languages: ['my-artifact'],
      label: { en: 'Domain Preview', 'zh-CN': '业务制品预览' },
      validate: (artifact) => {
        const parsed = JSON.parse(artifact.content) as Record<string, unknown>;
        return typeof parsed.title === 'string';
      },
      render: ({ artifact }) => {
        try {
          const data = JSON.parse(artifact.content) as { title?: unknown };
          return <div className="p-3 text-sm font-semibold">{typeof data.title === 'string' ? data.title : ''}</div>;
        } catch {
          return null;
        }
      },
    },
  ],
};
```

### Structured Follow-Up Clarification Protocol (`veronica-followup`)

Assistant responses may include an optional fenced JSON block:

````markdown
```veronica-followup
{
  "question": "Which angle would you like to expand next?",
  "options": ["Add visual prompts", "Shorten for mobile", "Export executive summary"]
}
```
````

`/workspace` parses this block safely (capped at 6 options, fail-safe on invalid JSON), strips it from the rendered markdown body, excludes it from code artifacts, and renders one-click follow-up chips beneath the reply.

### Built-in Reference Starter Plugins

- `apps/web/plugins/builtins.tsx` (`plugin.builtin-governance`): `/audit` compliance check skill + structured governed extension module tool result cards.
- `apps/web/plugins/starterTemplates.tsx` (`plugin.starter-templates`): domain-neutral reference templates demonstrating all `StudioPlugin` extension points — `/brief` (`structured-doc`), `/research` (`research-report`, `coding+browser`), `/deck` (`slide-deck`), and `/workflow` (`workflow-spec`, `coding+desktop`). Copy this file as a blueprint when authoring your own downstream business plugins.

---

## 2. Connecting `shell-echo/sandbox` as the Default Security Sandbox

Veronica integrates `shell-echo/sandbox` through the zero-dependency adapter `src/veronica/adapters/sandbox_boundary.py` (`SandboxProviderPort` / `ShellEchoSandboxAdapter`).

### Environment Configuration

| Variable | Required | Description |
| :--- | :---: | :--- |
| `VERONICA_SANDBOX_BASE_URL` | Optional | Base URL of the `shell-echo/sandbox` Composable API (`https://...` or loopback `http://127.0.0.1:...` / `http://localhost:...`). If unset, Veronica starts in honest fail-closed unconfigured mode. |
| `VERONICA_SANDBOX_TOKEN` | Optional | Bearer token matching `shell-echo/sandbox`'s `[server.api_auth]`. Never logged or returned to clients. |
| `VERONICA_SANDBOX_TIMEOUT_SECONDS` | Optional | HTTP timeout in seconds (default `30`, bounded to `5..315`). |

### Managed browser setup

Build the sandbox project's `profiles/full` image and enable the composite `full` capability with
`coding`, `browser`, and `desktop` registered, following the sandbox project's
`examples/deerflow/sandbox-full.toml`. Enable `FULL_ENABLE_X11=1` and `FULL_ENABLE_CDP=1`
for a visible Chromium session. The standalone `browser` slot can display a page but cannot
execute the Python driver. Keep the debugger on container loopback.

Check that the capability list includes `full` and test `sandbox_browser_open` in a disposable
workspace. Verify page text and the visible browser before relying on a successful HTTP status.
A login or verification challenge ends automated browsing for that turn. A challenge returned by
a shell request has no confirmed live page, so provide the data or choose another source.

### Security Invariants & Tenant Isolation

1. **Sig v2 Mandatory**: All tenant sandbox routes require `X-Veronica-Sig-Version: 2` (HMAC or Ed25519) plus tenant/principal identity binding and RBAC (`agent:grant:read` for reads, `agent:turn:execute` for provisioning, hot-attaching, exec, grants, and teardown).
2. **Deterministic Collision-Resistant Workspace IDs**: Each `(tenant_id, session_id)` maps to a deterministic, path-safe workspace identifier (`vrn-<digest>`), preventing cross-tenant workspace collisions or ID guessing.
3. **SSRF & Redirect Isolation**: Non-loopback plain `http://` URLs and embedded credentials are rejected at adapter construction; HTTP redirects are disabled so Bearer tokens cannot leak.
4. **Session-Scoped Grant Ownership**: One-time Web Gateway grants issued for `browser` / `desktop` / `vscode` slots are bound to `(tenant_id, session_id)` so foreign sessions or principals cannot revoke or enumerate another session's grants.
5. **Automatic Verified Session Erasure Teardown**: Erasing a session via `DELETE /v1/tenants/{tenant_id}/agent/sessions/{session_id}` automatically revokes tracked sandbox grants and destroys the attached sandbox workspace (best-effort so immutable session-erasure tombstones always succeed).

### Tenant Sandbox API Endpoints

- `GET /v1/tenants/{tenant_id}/sandbox/capabilities` — Discover sandbox connection health and enabled declarative capabilities.
- `GET /v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox` — Inspect sandbox workspace attachment state and active capability slots.
- `POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox` — Provision or ensure the session's composable sandbox workspace.
- `POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/capabilities/{capability}/ensure` — Hot-attach or reuse a capability slot (`coding`, `browser`, `desktop`, `vscode`, `jupyter`, or custom capability plugins).
- `POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/exec` — Execute a bounded command (`<= 32 KiB`, `timeout <= 300s`) inside the session's sandbox.
- `POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/grants` — Issue a short-lived one-time Web Gateway grant for a web-accessible capability slot.
- `DELETE /v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/grants/{grant_id}` — Immediately revoke a session-owned Web Gateway grant.
- `DELETE /v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox` — Tear down the session's sandbox workspace and revoke its active grants.
- `GET /v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/files?path=...` — List files under `/mnt/user-data/{workspace,uploads,outputs}`.
- `GET /v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/files/content?path=...` — Download or preview bounded file content (`<= 256 KiB`).
- `POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/sandbox/files` — Upload or write a bounded file (`<= 44 KiB`, staying safely under the 64 KiB HTTP body limit) into the session's sandbox.
- `GET /v1/tenants/{tenant_id}/agent/sessions/{session_id}/plan` — Read the session's active structured task execution plan.

---

## 3. Autonomous Execution Loop (Sandbox Tools, Planner & Context Compaction)

Passing `enable_sandbox_tools: true` and `enable_planner: true` (with `max_steps` up to `24`) on `/turns` or `/turns/stream` injects Veronica's built-in governed tools directly into `GovernedAgentLlmRunner`:

- **Sandbox Tools**: `sandbox_exec`, `sandbox_python` (persistent stateful code interpreter), `sandbox_list_files`, `sandbox_read_file`, `sandbox_write_file`, and `sandbox_ensure_capability`.
- **Live Planner Tool**: `update_plan` updates the session's structured task checklist and streams `plan_update` SSE events to `/workspace`.
- **Automatic Context Compaction**: Long multi-step loops automatically summarize older middle turns while preserving the system prompt, initial user goal, and trailing tool-call pairs, emitting transparent `context_compacted` SSE events.
- **Governance Unchanged**: Every tool call remains bounded by atomic budget-grant reservations, active grant checks, session CAS fencing, single-flight tool-call claims, optional HITL approval, and verified session-erasure cleanup.
