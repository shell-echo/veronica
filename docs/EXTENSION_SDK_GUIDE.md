# Veronica Extension SDK Guide

This guide documents how to build thin, maintainable vertical domain plugins on top of Veronica's platform extension foundation ([PLATFORM_EXTENSION_FOUNDATION.md](PLATFORM_EXTENSION_FOUNDATION.md)).

For downstream zero-conflict repository structure and upstream upgrade procedures, also see [BUSINESS_DEVELOPMENT_GUIDE.md](BUSINESS_DEVELOPMENT_GUIDE.md).

---

## 1. Plugin Registration Surfaces (`CAP-01`)

Veronica separates three plugin registration surfaces:

| Surface | Location | Purpose | Upstream Default |
| :--- | :--- | :--- | :--- |
| Core Plugins | `apps/web/studio.config.ts` (`corePlugins`) | Strictly domain-neutral platform capabilities (`builtinGovernancePlugin`) | Always enabled |
| Official Optional Packs | `apps/web/plugins/packs/{selection,catalog}.ts` | Opt-in first-party vertical packs selected via `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` (comma-separated allowlist, fail-closed on unknown pack IDs) | Default-off (`''`) |
| Downstream Customer Extensions | `apps/web/extensions/index.ts` & `policy.ts` | Downstream repository plugins, `/ext/<slug>` pages, starter skill overrides (`disabledStarterSkillIds`), and HITL policy additions | Empty stubs upstream |

### Disabling a Built-In Starter Skill (e.g. `/deck`)

Downstream extensions can replace or hide individual starter skills without patching `apps/web/studio.config.ts` (the built-in `/deck` starter skill ID in `apps/web/plugins/starterTemplates.tsx` is `skill.template.deck`):

```ts
import { defineStudioExtension } from '@/plugins/registry';

export const studioExtension = defineStudioExtension({
  disabledStarterSkillIds: ['skill.template.deck'],
  plugins: [/* your vertical StudioPlugin */],
});
```

### Centralized Fail-Closed Authorization

All plugin UI surfaces pass through `resolveAuthorizedStudioCapabilities(...)` ([pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts)):

- When `policyStatus !== 'ready'` (`loading`, `error`, or `null` policy) or the fetched policy scope key does not match the current `(tenantId, principalId, appId, authGen, catalogRefreshSeq)`, **every** plugin skill, panel, renderer, and structured live stream fails closed synchronously.
- When `policy.enforced === true`, a skill or panel is only exposed if BOTH its RBAC permission and `allowed_ui_skills` / `allowed_ui_extensions` allow it. A plugin-owned skill that depends on an unauthorized UI extension is also withheld.

---

## 2. Read-Only Workspace Host SDK & Fullscreen `/ext/<slug>` (`CAP-02`)

Workspace panels (`WorkspaceInspectorPanel`) and artifact renderers (`ArtifactRenderer`) receive a read-only `host?: StudioPluginHost` ([studioPluginHost.ts](../apps/web/lib/workspace/studioPluginHost.ts)):

- `host.view` (`StudioPluginView`): Strictly scoped read-only workspace projection exposing `sessionId`, `activeBranchLeafId`, `isStreaming`, `streamMode`, `activeSkill`, `planSteps`, `deliveries`, and `pendingDeliveries` (never `csrfToken`, `tenantId`, raw SSE frames, or unredacted tool payloads).
- `host.actions` (`StudioPluginActions`): Safe client navigation and composer prefill methods: `prefillComposer(text)`, `openInspectorTab(tabId)`, `selectArtifact(artifactId)`, and `openExtensionPage(slug, params?)`.
- Both `keepAlive` and non-`keepAlive` right-rail panels receive identical inputs built by `buildPluginPanelRenderInput(...)` and are scoped by `(tenantId, principalId, appId, sessionId, bindingRev, authGen, panelId)`.
- Writable server mutation actions (`requestAction`) are intentionally not exposed until `CAP-03` server persistence lands.

### Fullscreen Studio Pages (`/ext/<slug>`)

An `ExtensionPageDefinition` may opt into `layout: 'fullscreen-studio'` to occupy the full viewport (`StudioShell` `viewportLock`) without the default padded header wrapper. Extension pages receive:

- `sessionSummary`: CSRF-free session identity summary (`authenticated`, `principalId`, `roles`, `tenantPermissions`, `platformPermissions`, `rbacEnabled`, `appId`) — preferred over legacy `sessionInfo`.
- `searchParams`: Read-only URL query parameters (`sessionId`, `branchLeafId`, `artifactId`, `raw`) for resource localization (all data fetches must still re-authorize against the server).

---

## 3. Structured Streaming & CoW Document Reducer (`CAP-04`)

Use the shared streaming and copy-on-write reducer stack for live incremental document canvases (such as article layout, slide outlines, or structured cards):

1. **Declare structured stream language(s)** on `StudioPlugin.structuredStreamLanguages` (e.g. `structuredStreamLanguages: ['my-jsonl']`) alongside a matching `ArtifactRenderer` (`languages: ['my-jsonl']`) and optional `summarizeStructuredArtifact` / `renderInlineCard` hooks so `MarkdownMessage` renders domain-appropriate inline cards without hardcoding domain ops in core workspace code.
2. **Consume `liveSnapshot` directly** in your `ArtifactRenderer` (from `LiveArtifactSnapshot`, scoped by `(tenantId, principalId, sessionId, appId, branchLeafId, bindingRev, authGen)`).
3. **Reduce NDJSON/JSONL ops with `reduceStructuredDocumentSnapshots(...)`** ([structuredDocumentReducer.ts](../apps/web/lib/workspace/structuredDocumentReducer.ts)):
   - Exposes `status` values `'idle' | 'streaming' | 'commit_received' | 'committed' | 'interrupted' | 'conflict' | 'invalid'`.
   - Separates **fence closure** from **committed revision**: with `requireCommitOp` (default `true`), closing a fence without a valid terminal `{"op":"commit"}` op, with non-integer `expectedBlocks`/`expectedEntities`, with count mismatch, with post-commit mutations, with duplicate commits, or with fatal parse/record errors NEVER advances `committed.revision` and preserves the last valid committed snapshot.
   - Isolates multi-document streams by `documentId` (`committedByDocumentId`) and guarantees idempotent replay of identical snapshots.
4. **Right-Pane Focus Arbitration** ([inspectorArbitration.ts](../apps/web/lib/workspace/inspectorArbitration.ts)):
   - Explicit user dismiss (`manual_close`) is respected until the user explicitly re-opens (`manual_open`) or switches session.
   - Active structured live streams take precedence over background sandbox discovery.

---

## 4. Compiler-Scoped Track 2 Preview & Shared Canvas Kit (`CAP-05`)

For deterministic compiler-emitted scriptless HTML/SVG previews:

- **`verifyCompiledScriptlessHtml(input, policy)`** ([compilerOutputGuard.ts](../apps/web/lib/workspace/compilerOutputGuard.ts)): Deterministic structural verification checking UTF-8 byte cap, open/close tag balance, max DOM depth, explicit tag & attribute allowlists, forbidden comments/CDATA/PI/DOCTYPE, unquoted/duplicate attributes, URI/style safety, and policy-scoped SMIL attributes.
- **`verifyCompiledFragmentInBrowserDom(input, policy)`** ([compilerOutputGuard.ts](../apps/web/lib/workspace/compilerOutputGuard.ts)): Invokes `verifyCompiledScriptlessHtml` followed by standard browser `DOMParser` validation verifying `namespaceURI` (`xhtml` vs `svg`) and tree depth. Invoked automatically by `CompilerOnlyScriptlessFrame`.
- **`CompilerOnlyScriptlessFrame`** ([CompilerOnlyScriptlessFrame.tsx](../apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx)): Defaults to the conservative semantic-prose `CONSERVATIVE_SCRIPTLESS_POLICY`; vertical domain plugins pass their own domain-scoped policy explicitly (including optional `validateElement` hooks for domain-specific SMIL constraints). Mounts verified fragments inside `<iframe sandbox="" referrerPolicy="no-referrer">` with strict CSP (`default-src 'none'; script-src 'none'; connect-src 'none'`).
- **`LiveCanvasShell`** ([LiveCanvasShell.tsx](../apps/web/components/workspace/LiveCanvasShell.tsx)): Reusable studio header, device/mode controls, sticky-scroll body, and footer status chrome.
- **`htmlCompileUtils.ts`** ([htmlCompileUtils.ts](../apps/web/lib/workspace/htmlCompileUtils.ts)): Shared `escHtml`, `utf8ByteLength`, `buildSafeDownloadableHtmlDocument` (escapes `<title>`), `copyDualMimeHtmlToClipboard`, and `triggerTextFileDownload`. Plugins should run independent final-artifact validation before clipboard copy or file download.

> **Security Note**: Track 2 is strictly for deterministic compiler-emitted output. Never pass arbitrary untrusted third-party HTML directly to `CompilerOnlyScriptlessFrame` as a general sanitizer.

---

## 5. Self-Describing B08 Governed Modules (`CAP-07`)

A governed B08 module under `modules/<module_dir>/` or `VERONICA_EXTRA_MODULES_DIR` may declare four optional self-describing fields in `manifest.json` (sealed inside `manifest_digest`):

```json
{
  "format": "veronica-module-manifest-v1",
  "module_id": "my-governed-tool",
  "version": "0.1.0",
  "entrypoint": "module.py",
  "entrypoint_sha256": "sha256:...",
  "dependency_ids": [],
  "prototype_only": true,
  "description": "Concise single-purpose description of what this module does.",
  "side_effect_level": "read_only",
  "annotations": {
    "title": "My Governed Tool",
    "readOnlyHint": true,
    "destructiveHint": false,
    "idempotentHint": true,
    "openWorldHint": false
  },
  "input_schema": {
    "type": "object",
    "properties": {
      "query": { "type": "string", "minLength": 1, "maxLength": 200 }
    },
    "required": ["query"],
    "additionalProperties": false
  },
  "manifest_digest": "sha256:..."
}
```

### Strict Validation Rules (Fail-Closed)

- Manifest file size `<= 64 KiB`, strict UTF-8, duplicate JSON keys rejected, non-finite numbers (`NaN`/`Infinity`) rejected.
- `description`: non-empty string `<= 512` chars, no NUL bytes.
- `side_effect_level`: one of `'read_only'`, `'bounded_write'`, `'external_side_effect'`.
- `annotations`: allowlisted `title` (`<= 128` chars) and strict boolean hints (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`).
- `input_schema`: root `type: "object"`, canonical UTF-8 size `<= 16 KiB`, max depth `8`, max nodes `256`, allowlisted JSON Schema keywords only (no `$ref`, `$defs`, remote references, or arbitrary extension keywords).
- Validated descriptors are consumed uniformly by MCP (`tools/list`, respecting MCP protocol version annotation rules), ordinary Agent tool loops, Session Agent turns, and Streaming Session Agent turns — only for admitted `active` modules allowed by RBAC and tenant/app capability entitlements.

---

## 6. Provisional In-Turn Deliveries & Stream Mode (`CAP-06`, `CAP-11`)

- **Provisional Deliveries (`CAP-06`)**: In-turn `artifact_published` and `artifact_status_changed` SSE events update `liveDeliveries.ts` (`published_pending -> awaiting_catalog -> confirmed | unavailable -> removed`), scoped by `(tenantId, principalId, sessionId, appId, branchLeafId, bindingRev, authGen)` and `runId`, so panels show mid-turn delivery progress without bypassing `artifacts.ts` `currentDeliveries()` catalog verification.
- **Stream Mode (`CAP-11`)**: `turn_start`, `turn_end`, and `agent_end` expose real adapter-reported `stream_mode` (`'incremental'`, `'buffered_fallback'`, or `'unknown'`), stored per session and surfaced to plugins via `host.view.streamMode`.

---

## 7. Required Companion `README.md` for Official Plugin Packs

Every official optional plugin pack under `apps/web/plugins/<pack>/` (registered in `apps/web/plugins/packs/catalog.ts`) **must** include a companion `README.md` (and optional `README.zh-CN.md`) covering:

1. **Pack / Plugin Identity & Enablement**: pack ID, skill/panel/renderer IDs, build-time `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` opt-in, and runtime RBAC / `capabilityUiPolicy` gating.
2. **Consumed Platform Capabilities**: explicit `CAP-*` list proving the plugin reuses platform primitives instead of duplicating infrastructure.
3. **Directory Layout & Protocol**: file map, structured stream / AST schema overview, and domain safety invariants.
4. **Verification Commands & Honest Boundaries**: exact automated test/build commands plus any manual operator QA boundaries.

Reference example: [apps/web/plugins/wechat/README.md](../apps/web/plugins/wechat/README.md) ([中文](../apps/web/plugins/wechat/README.zh-CN.md)). Compliance (presence, relative link resolution, and human-doc hygiene) is enforced automatically in CI by [test_platform_foundation_sync.py](../tests/integration/test_platform_foundation_sync.py).
