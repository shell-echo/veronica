<p align="right"><a href="EXTENSION_SDK_GUIDE.md"><strong>English</strong></a> · <a href="EXTENSION_SDK_GUIDE.zh-CN.md">简体中文</a></p>

# Veronica Extension SDK Guide

This hands-on reference shows how to build thin, maintainable vertical plugins, declarative skills, and governed modules on top of Veronica's platform extension foundation ([PLATFORM_EXTENSION_FOUNDATION.md](PLATFORM_EXTENSION_FOUNDATION.md), `CAP-01`–`CAP-14`).

**Quick Navigation (Jump by Task)**:

| What Are You Building? | Section |
| :--- | :--- |
| Registering plugins, overriding starter skills, or checking RBAC/entitlements | [1. Registration & Authorization (`CAP-01`)](#1-plugin-registration-surfaces--fail-closed-authorization-cap-01) |
| Building a right-rail panel or fullscreen `/ext/<slug>` studio | [2. Scoped Host SDK & `/ext/<slug>` (`CAP-02`)](#2-scoped-workspace-host-sdk--fullscreen-extslug-cap-02) |
| Saving versioned drafts (CAS) or enforcing server-side HITL approval | [3. Session Documents & Actions (`CAP-03`)](#3-session-structured-documents--server-side-action--hitl-protocol-cap-03) |
| Streaming incremental structured JSONL canvases | [4. CoW Streaming & Focus Arbitration (`CAP-04`)](#4-structured-streaming-cow-reducer--right-pane-focus-arbitration-cap-04) |
| Rendering scriptless HTML/SVG previews, slide stages, or local QR codes | [5. Scriptless Preview & Canvas/QR Kit (`CAP-05`)](#5-compiler-scoped-scriptless-preview--shared-canvas-kit-cap-05) |
| Adding governed backend Python modules or external declarative skills | [6. Extension Modules & External Skills (`CAP-07`, `CAP-08`)](#6-self-describing-governed-extension-modules--external-governed-skill-catalog-cap-07-cap-08) |
| Exporting multi-artifact ZIPs or mobile PNG/JPEG handoffs | [7. Deliveries, ZIP Export & Media Handoff (`CAP-06`, `CAP-11`, `CAP-14`)](#7-provisional-deliveries-stream-mode-governed-zip-export--isolated-media-handoff-cap-06-cap-11-cap-14) |
| Packaging an official optional plugin pack | [8. Required Pack README (`CAP-01`)](#8-required-companion-readmemd-for-official-plugin-packs) |

> **Governance & Reuse Reminder**: Check [BUSINESS_DEVELOPMENT_GUIDE.md](BUSINESS_DEVELOPMENT_GUIDE.md) for zero-conflict upgrade layout, [PLATFORM_REQUIREMENT_INTAKE.md](PLATFORM_REQUIREMENT_INTAKE.md) before proposing new platform primitives, and [TERMINOLOGY.md](TERMINOLOGY.md) for plain-language explanations of CAS, SoD, HITL, and CoW. `CAP-01`–`CAP-14` run at the internal application layer (`prototype_only=true`, `production_approved=false`).

---

## 1. Plugin Registration Surfaces & Fail-Closed Authorization (`CAP-01`)

Veronica strictly separates three plugin registration surfaces:

| Surface | Location | Purpose | Upstream Default |
| :--- | :--- | :--- | :--- |
| Core Plugins | `apps/web/studio.config.ts` (`corePlugins`) | Strictly domain-neutral platform capabilities (`builtinGovernancePlugin`) | Always enabled |
| Official Optional Packs | `apps/web/plugins/packs/{selection,catalog}.ts` | Opt-in first-party vertical packs selected via `VITE_VERONICA_PLUGIN_PACKS` (legacy `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` fallback; comma-separated allowlist, fail-closed on unknown tokens) | Default-off (`''`) |
| Downstream Customer Extensions | `apps/web/extensions/index.ts` & `policy.ts` | Downstream plugins, `/ext/<slug>` pages, starter skill overrides (`disabledStarterSkillIds`), and additive HITL policy tools | Empty stubs upstream |

### Disabling or Replacing a Built-In Starter Skill

Downstream extensions can hide or replace individual starter skills without editing `apps/web/studio.config.ts` (the built-in `/deck` starter skill ID in `apps/web/plugins/starterTemplates.tsx` is `skill.template.deck`):

```ts
import { defineStudioExtension } from '@/plugins/registry';

export const studioExtension = defineStudioExtension({
  disabledStarterSkillIds: ['skill.template.deck'],
  plugins: [/* your vertical StudioPlugin */],
  pages: [/* optional /ext/<slug> ExtensionPageDefinition */],
});
```

### Centralized Fail-Closed Authorization

All plugin UI surfaces pass through `resolveAuthorizedStudioCapabilities(...)` ([pluginAuthorization.ts](../apps/web/lib/workspace/pluginAuthorization.ts)):

- When `policyStatus !== 'ready'` (`loading`, `error`, or `null` policy) or the fetched policy scope key does not match the active `(tenantId, principalId, appId, authGen, catalogRefreshSeq)`, **every** plugin skill, inspector panel, artifact renderer, and structured live stream fails closed synchronously.
- When `policy.enforced === true`, authorization applies per surface:
  - **Skills**: gated by `allowed_ui_skills`; if a skill belongs to a plugin that declares `structuredStreamLanguages` or `workspacePanels`, that plugin must also appear in `allowed_ui_extensions`.
  - **Workspace Panels**: gated by RBAC (`hasPermission(panel.permission)`) AND, when `policy.enforced === true`, the owning plugin in `allowed_ui_extensions`.
  - **Tool/Artifact Renderers & Structured Stream Languages**: gated strictly by `allowed_ui_extensions`.
- Enabling an official pack at build time (`VITE_VERONICA_PLUGIN_PACKS=wechat-article,xiaohongshu-note`) only registers it in the Studio catalog (and emits it into `dist/studio/ui-capabilities.manifest.json`); runtime visibility remains governed by tenant/app entitlements and RBAC.

---

## 2. Scoped Workspace Host SDK & Fullscreen `/ext/<slug>` (`CAP-02`)

Workspace inspector panels (`WorkspaceInspectorPanel`) and artifact renderers (`ArtifactRenderer`) receive a scope-fenced `host?: StudioPluginHost` ([studioPluginHost.ts](../apps/web/lib/workspace/studioPluginHost.ts)):

```ts
export interface StudioPluginHost {
  view: StudioPluginView;
  actions: StudioPluginActions;
  workspace?: StudioWorkspaceClient;
}

export interface StudioPluginView {
  sessionId: string;
  activeBranchLeafId: string | null;
  isStreaming: boolean;
  streamMode: 'incremental' | 'buffered_fallback' | 'unknown';
  activeSkill: WorkspaceSkill | null;
  planSteps: readonly StudioPluginPlanStepView[];
  deliveries: readonly StudioPluginDeliveryView[];
  pendingDeliveries: readonly StudioPluginPendingDeliveryView[];
}

export interface StudioWorkspaceClient {
  listDocuments: () => Promise<readonly StudioDocumentView[]>;
  getDocument: (docId: string) => Promise<StudioDocumentView | null>;
  saveDocument: (docId: string, input: StudioDocumentSaveInput) => Promise<StudioDocumentSaveResult>;
}

export interface StudioPluginActions {
  prefillComposer: (text: string) => void;
  openInspectorTab: (tabId: string) => void;
  selectArtifact: (artifactId: string) => void;
  openExtensionPage: (slug: string, params?: Readonly<Record<string, string>>) => void;
  listActions?: () => Promise<readonly StudioActionView[]>;
  requestAction?: (input: StudioActionRequestInput) => Promise<StudioActionMutationResult>;
  cancelAction?: (actionId: string, reason?: string) => Promise<StudioActionMutationResult>;
}
```

### Security & Consistency Invariants

- **DTO-Scoped Secret & Authority Separation**:
  - `StudioPluginHost` NEVER exposes `csrfToken`, `tenantId`, `approval_token`, raw SSE frames, unredacted `toolCards`, or `approve`/`consume` methods (those stay strictly in trusted Studio chrome and server routes).
  - Because plugins and `/ext/<slug>` pages still run in the same trusted browser bundle (and `/ext/<slug>` keeps legacy `sessionInfo` for backward compatibility), treat `StudioPluginHost` and `sessionSummary` as clean least-privilege interface boundaries rather than a hostile-code sandbox.
- **Stale-Session Write Protection (`scopeEpoch` Fencing)**: When a user switches sessions quickly (e.g., Session A → B → A) while a `keepAlive` panel has an async request in flight, `createScopedStudioMutationClients(...)` compares both `sessionId` and a monotonic `scopeEpoch` before sending and returning. Stale writes fail closed with `{ ok: false, status: 409, error: 'session-switched-mid-flight' }` (reads return empty/`null`), preventing cross-session data corruption.
- **Identical Panel Contexts**: Both `keepAlive` and non-`keepAlive` right-rail panels receive identical inputs assembled by `buildPluginPanelRenderInput(...)`, scoped by `(tenantId, principalId, appId, sessionId, bindingRev, authGen, panelId)`.

### Example: Saving a Versioned Draft & Requesting a Governed Action

```ts
async function saveAndRequestExport(host: StudioPluginHost, docId: string, nextPayload: Record<string, unknown>) {
  if (!host.workspace || !host.actions.requestAction) {
    return null;
  }

  // 1. Read current document (null when creating revision 1 from expectedRevision = 0)
  const existing = await host.workspace.getDocument(docId);
  const expectedRevision = existing ? existing.revision : 0;

  // 2. CAS save with explicit idempotency key and optional strong If-Match ETag
  const saved = await host.workspace.saveDocument(docId, {
    documentType: 'deck.outline',
    expectedRevision,
    idempotencyKey: `save-${docId}-r${expectedRevision + 1}-${crypto.randomUUID().slice(0, 8)}`,
    expectedBranchLeafId: host.view.activeBranchLeafId,
    ifMatch: existing ? existing.etag : '"0"',
    payload: nextPayload,
  });
  if (!saved.ok) {
    // Handle HTTP 409 revision-conflict / 412 document-if-match-failed by reloading
    return null;
  }

  // 3. Request a server-governed action (approval stays outside plugin scope)
  const requested = await host.actions.requestAction({
    actionType: 'export.deck_bundle',
    idempotencyKey: `act-export-${docId}-r${saved.document.revision}`,
    docId: saved.document.docId,
    expectedRevision: saved.document.revision,
    expectedBranchLeafId: host.view.activeBranchLeafId,
    requiresApproval: true,
    payload: { format: 'zip', revision: saved.document.revision },
  });
  if (!requested.ok) {
    return null;
  }

  // Render the returned sanitized StudioActionView (`actionId`, `status`, `requiresApproval`)
  // inside your plugin panel; `approval_token` is never returned to plugins.
  return requested.action;
}
```

> **Current UI Status Note**: Veronica's backend implements the full `CAP-03` approval lifecycle (`GET .../approval-view`, `POST .../approve`, `POST .../consume`), while Web Studio does **not** yet ship a dedicated built-in inspector tab for server `approval_token` sign-off (full UI cutover from BFF `X-Studio-Hitl-Approved: 1` confirmation remains tracked follow-up work under `CAP-03`).

### Fullscreen Studio Pages (`/ext/<slug>`)

An `ExtensionPageDefinition` may opt into `layout: 'fullscreen-studio'` to occupy the full viewport (`StudioShell` `viewportLock`) without the default padded header wrapper. Extension pages run as trusted application modules and receive:

- `sessionSummary` (`StudioPageSessionSummary`): CSRF-free identity projection (`authenticated`, `principalId`, `roles`, `tenantPermissions`, `platformPermissions`, `rbacEnabled`, `appId`) — preferred over legacy `sessionInfo` (which is still passed for backward compatibility and may include `csrfToken`).
- `searchParams` (`ExtensionPageSearchParams`): Read-only query parameters (`sessionId`, `branchLeafId`, `artifactId`, `raw`) for locating resources; every data fetch must still re-authorize against the server.

---

## 3. Session Structured Documents & Server-Side Action / HITL Protocol (`CAP-03`)

`CAP-03` provides durable session-scoped JSON documents with optimistic CAS plus a server-authoritative action state machine with one-time `approval_token` issuance, optional Separation of Duties (SoD), and verified session-erasure tombstones (`src/veronica/session_actions.py`, `src/veronica/adapters/session_action_store.py`).

### HTTP Endpoints (Tenant-Authenticated, Sig v2)

All routes live under `/v1/tenants/{tenant_id}/agent/sessions/{session_id}/`:

| Method & Path | Purpose | Key Request Fields / Headers |
| :--- | :--- | :--- |
| `GET documents` | List active session structured documents | — |
| `GET documents/{doc_id}` | Fetch one document (`revision`, `etag`, `payload`, `payload_digest`) | — |
| `PUT documents/{doc_id}` | CAS upsert with idempotency | Header `X-Veronica-Idempotency-Key` (or body `idempotency_key`), optional strong `If-Match`; body: `document_type`, `expected_revision`, `payload`, optional `expected_branch_leaf_id` |
| `GET actions` | List persisted session actions (never returns plaintext `approval_token`) | — |
| `POST actions` | Create governed action with idempotency & optional doc/branch binding | Header `X-Veronica-Idempotency-Key` (or body `idempotency_key`); body: `action_type`, optional `target_id`, `doc_id`, `expected_revision`, `expected_branch_leaf_id`, `requires_approval`, `enforce_sod`, `ttl_seconds`, `payload` |
| `GET actions/{action_id}/approval-view` | Redacted minimal view for SoD approvers (omits raw sensitive payloads) | Requires approver RBAC when reviewing another principal's action |
| `POST actions/{action_id}/approve` | Approve an `awaiting_approval` action and mint one-time `approval_token` | Optional `{ "reason": "..." }`; response returns plaintext `approval_token` **once** (only SHA-256 hash stored at rest) |
| `POST actions/{action_id}/reject` | Reject an `awaiting_approval` action | Optional `{ "reason": "..." }` |
| `POST actions/{action_id}/cancel` | Cancel a non-terminal action and invalidate any minted token | Optional `{ "reason": "..." }` |
| `POST actions/{action_id}/consume` | Atomically verify & consume an `approved` action (single-use) | `{ "approval_token": "vact_..." }` (when `requires_approval=true`) |

### Action Lifecycle State Machine

```mermaid
stateDiagram-v2
    [*] --> awaiting_approval: POST /actions (requires_approval=true, enforce_sod=true, or sensitive prefix)
    [*] --> approved: POST /actions (non-sensitive, requires_approval=false, enforce_sod=false)
    awaiting_approval --> approved: POST /approve (mints one-time approval_token)
    awaiting_approval --> rejected: POST /reject
    awaiting_approval --> cancelled: POST /cancel
    awaiting_approval --> expired: TTL elapsed
    approved --> consumed: POST /consume or turn/handoff action_approval
    consumed --> execution_failed: Downstream execution failure after claim
    approved --> cancelled: POST /cancel (invalidates token)
    approved --> expired: TTL elapsed
```

### Mandatory Limits, Formats & Security Rules

- **Identifier & Header Patterns** (`doc_id`, `document_type`, `action_type`, `target_id`, and `idempotency_key` all additionally reject `..`):
  - `doc_id`: `^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`
  - `document_type`: `^[a-z0-9][a-z0-9._-]{0,47}$`
  - `action_id`: `^act_[0-9a-f]{32}$`
  - `action_type`: `^[a-z0-9][a-z0-9._:-]{0,63}$`
  - `target_id`: `^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$`
  - `idempotency_key`: `^[A-Za-z0-9._:-]{8,128}$` (required in header `X-Veronica-Idempotency-Key` or JSON body; if both are sent they must match)
  - Strong `If-Match`: `^"(?:0|[1-9][0-9]{0,18}|sha256:[0-9a-f]{64})"$` (weak `W/` tags rejected)
  - `approval_token`: `^vact_[A-Za-z0-9_-]{32,96}$`
- **Hard Size & Quota Bounds**:
  - Document `payload`: `<= 512 KiB` canonical UTF-8; action `payload`: `<= 64 KiB`; max JSON nesting depth `24`; duplicate JSON keys and `NaN`/`Infinity` rejected fail-closed.
  - Per-session hard caps: max `64` documents and max `256` actions (action idempotency keys live on the actions table and are bounded by the `256`-action cap).
  - Document idempotency record retention (backend difference): SQLite prunes oldest document idempotency records beyond `512` per session; the PostgreSQL adapter does not currently run matching `512`-record eviction on insert.
  - Action TTL: `30`–`3600` seconds (default `900` seconds).
- **Server-Forced Sensitive Prefixes & SoD**: Any `action_type` starting with `sensitive.`, `publish.`, `delete.`, `handoff.`, `external.`, `tool.`, `export.`, or `turn.`, OR any action with `enforce_sod = true`, **unconditionally forces** `requires_approval = true` (entering `awaiting_approval`) on the server regardless of caller `requires_approval`.
- **Separation of Duties (SoD)**: When `enforce_sod = true`, the server requires RBAC to be enabled (`action-sod-rbac-required` otherwise) and forbids the requester from approving their own action (`action-sod-violation`). Approvers use `GET .../approval-view` for redacted review.
- **Mandatory Consumption & Payload Binding on Turn & Handoff Paths**:
  - Set `VERONICA_REQUIRE_TURN_ACTION_APPROVAL_TOOLS`:
    - When set to `*`, approval is **unconditionally required on every turn**, even when the effective tool set is empty.
    - When set to a comma-separated list of tool names, approval is required whenever any configured tool is present in the turn's effective tool set (evaluated before turn execution, regardless of whether the model later invokes that tool).
  - Set `VERONICA_REQUIRE_HANDOFF_ACTION_APPROVAL=1` to require an approved `action_approval` object on `POST .../handoffs`.
  - Pass `{ "action_approval": { "action_id": "act_<32-hex>", "approval_token": "vact_<token>" } }` in the turn or handoff JSON body. The server atomically consumes the action (`approved -> consumed`, transitioning `consumed -> execution_failed` only if downstream execution fails after claim) and enforces exact binding:
    - `target_id` must match `session_id` for both `turn.execute` and `handoff.create`.
    - `turn.execute` checks the canonical payload digest of `{ model, work_order_id, message_sha256, allowed_tools }`, where `model` is the post-routing `resolved_model`, `work_order_id` is coerced to string (`""` if omitted), `message_sha256` is the SHA-256 of the post-skill-expansion `effective_user_message` (which can differ from the raw request when auto-routing or skill expansion applies), and `allowed_tools` is the sorted unique effective tool list.
    - `handoff.create` checks the canonical payload digest of `{ revision_ids, title, plain_text, ttl_seconds }` using trimmed `revision_ids`, trimmed `title` (default `""`), `plain_text` (default `""`), and `ttl_seconds` (default `900`).
    - `app_id` always binds; branch binding (`action-branch-binding-mismatch`) is enforced when the created action specifies `expected_branch_leaf_id`.
- **Verified Session Erasure**: Erasing a session purges all session documents, actions, idempotency records, and token hashes and installs an erasure tombstone; subsequent reads or writes fail closed with `410 session-erased`.

### Common Error Codes (`CAP-03`)

| HTTP Status | Error Code(s) | Meaning & Recommended Action |
| :--- | :--- | :--- |
| `400` | `document-invalid-doc-id`, `document-invalid-type`, `action-invalid-type`, `idempotency-key-required`, `idempotency-key-header-body-mismatch`, `invalid-if-match-header`, `json-duplicate-key-rejected`, `json-max-depth-exceeded` | Request failed strict validation; fix identifier, header, or JSON structure |
| `403` | `action-approval-required`, `action-invalid-approval-token`, `action-owner-mismatch`, `action-sod-rbac-required`, `action-sod-violation` | Missing approval, invalid/revoked token, cross-principal access, or SoD policy denial |
| `404` | `action-not-found` | Action does not exist in this `(tenant_id, session_id)` |
| `409` | `revision-conflict`, `branch-leaf-conflict`, `idempotency-key-payload-mismatch`, `action-already-consumed`, `action-expired`, `action-document-revision-drift`, `action-payload-digest-mismatch`, `session-document-limit-exceeded`, `session-action-limit-exceeded` | Optimistic CAS conflict, stale branch/doc revision, expired/consumed action, or per-session cap reached |
| `410` | `session-erased` | Session has been erased under verified session erasure; do not retry |
| `412` | `document-if-match-failed` | Strong `If-Match` ETag did not match current document revision or digest |

---

## 4. Structured Streaming, CoW Reducer & Right-Pane Focus Arbitration (`CAP-04`)

Use the shared streaming and copy-on-write (CoW) reducer stack for incremental structured canvases (such as article layouts, slide outlines, or card boards):

1. **Declare structured stream language(s)** on `StudioPlugin.structuredStreamLanguages` (e.g. `structuredStreamLanguages: ['my-jsonl']`) alongside a matching `ArtifactRenderer` (`languages: ['my-jsonl']`) and optional `summarizeStructuredArtifact` / `renderInlineCard` hooks so `MarkdownMessage` renders domain cards without hardcoding domain ops in core workspace code.
2. **Consume `liveSnapshot` directly** in your `ArtifactRenderer` (`LiveArtifactSnapshot` is automatically scoped by `(tenantId, principalId, sessionId, appId, branchLeafId, bindingRev, authGen)`).
3. **Reduce NDJSON/JSONL operations with `reduceStructuredDocumentSnapshots(...)`** ([structuredDocumentReducer.ts](../apps/web/lib/workspace/structuredDocumentReducer.ts)):
   - Exposes `status`: `'idle' | 'streaming' | 'commit_received' | 'committed' | 'interrupted' | 'conflict' | 'invalid'`.
   - Strictly separates **fence closure** from **committed revision**: with `requireCommitOp` (default `true`), closing a fence without a valid terminal `{"op":"commit"}` op, with non-integer `expectedBlocks`/`expectedEntities`, with count mismatch, with post-commit mutations, with duplicate commits, or with fatal parse/record errors NEVER advances `committed.revision` and preserves the last valid committed snapshot.
   - Isolates multi-document streams by `documentId` (`committedByDocumentId`), guarantees idempotent replay of identical snapshots, computes single-pass O(N) lineage scope keys (`computeStructuredDocumentScopeKey`), and exposes read-only `canExportCommitted` / `isCommittedDocumentExportable` and `onlyCommitCountMismatch` / `isOnlyCommitCountMismatch` predicates without weakening commit invariants.
4. **Bounded Follow-Up Control Fence Stripping** ([followups.ts](../apps/web/lib/workspace/followups.ts)):
   - `extractFollowUpsFromContent` and `stripFollowUpFences` use an O(n) CommonMark line-based fence scanner so standalone `veronica-followup` control fences (valid, malformed, or unclosed mid-stream) never leak raw JSON into chat bubbles or copied prose, while nested documentation examples inside outer fences remain untouched.
5. **Right-Pane Focus Arbitration** ([inspectorArbitration.ts](../apps/web/lib/workspace/inspectorArbitration.ts)):
   - Explicit user dismiss (`manual_close`) is respected until the user explicitly re-opens (`manual_open`) or switches session.
   - Active structured live streams take precedence over background sandbox discovery.

---

## 5. Compiler-Scoped Scriptless Preview & Shared Canvas Kit (`CAP-05`)

### Compiler-Scoped Scriptless Preview Guard & Frame

For deterministic compiler-emitted scriptless HTML/SVG previews:

- **`verifyCompiledScriptlessHtml(input, policy)`** ([compilerOutputGuard.ts](../apps/web/lib/workspace/compilerOutputGuard.ts)): Deterministic structural verification checking UTF-8 byte cap, open/close tag balance, max DOM depth, explicit tag & attribute allowlists, forbidden comments/CDATA/PI/DOCTYPE, unquoted/duplicate attributes, URI/style safety, and policy-scoped SMIL attributes.
- **`verifyCompiledFragmentInBrowserDom(input, policy)`** ([compilerOutputGuard.ts](../apps/web/lib/workspace/compilerOutputGuard.ts)): Runs `verifyCompiledScriptlessHtml` followed by standard browser `DOMParser` validation verifying `namespaceURI` (`xhtml` vs `svg`) and tree depth. Invoked automatically by `CompilerOnlyScriptlessFrame`.
- **`CompilerOnlyScriptlessFrame`** ([CompilerOnlyScriptlessFrame.tsx](../apps/web/components/workspace/CompilerOnlyScriptlessFrame.tsx)): Defaults to the conservative semantic-prose `CONSERVATIVE_SCRIPTLESS_POLICY`; vertical domain plugins pass their own domain-scoped policy explicitly (including optional `validateElement` hooks for domain-specific SMIL constraints). Mounts verified fragments inside `<iframe sandbox="" referrerPolicy="no-referrer">` with strict CSP (`default-src 'none'; script-src 'none'; connect-src 'none'`).

> **Security Note**: This compiler-scoped scriptless HTML/SVG sandbox is strictly for deterministic compiler-emitted output. Never pass arbitrary untrusted third-party HTML directly to `CompilerOnlyScriptlessFrame` as a general sanitizer.

### Shared Canvas, Presentation Stage & Local QR Kit

- **`LiveCanvasShell`**, **`LiveCodeStreamPane`**, **`LiveStudioSplitPane`** & **`useStudioTransientState`** ([LiveCanvasShell.tsx](../apps/web/components/workspace/LiveCanvasShell.tsx), [LiveCodeStreamPane.tsx](../apps/web/components/workspace/LiveCodeStreamPane.tsx), [LiveStudioSplitPane.tsx](../apps/web/components/workspace/LiveStudioSplitPane.tsx), [useStudioTransientState.ts](../apps/web/components/workspace/useStudioTransientState.ts), [liveJsonlView.ts](../apps/web/lib/workspace/liveJsonlView.ts)): Reusable studio header/alert/compliance shell, sticky-scroll JSONL + compiled-source viewer, `@container`-responsive split workspace, and document-scoped transient feedback + monotonic async export generation (`useAsyncExportGuard`, separated from genesis scope keys).
- **Unicode/CJK SVG Typography, Static SVG Rasterization & Pure-TS Store ZIP** ([svgTextLayout.ts](../apps/web/lib/workspace/svgTextLayout.ts), [staticSvgPolicy.ts](../apps/web/lib/workspace/staticSvgPolicy.ts), [storeZip.ts](../apps/web/lib/workspace/storeZip.ts), [svgRasterize.browser.ts](../apps/web/lib/workspace/svgRasterize.browser.ts)):
  - `layoutSvgText` / `measureTextUnits` / `computeBadgeLayout`: zero-DOM Unicode grapheme-safe CJK kinsoku text layout and dynamic pill sizing.
  - `prepareSafeSvgForRasterization` + `STRICT_STATIC_SVG_RASTER_POLICY`: non-relaxable static SVG contract rejecting XML DTD/PI/CDATA/comments, scripts, foreign elements, external references, and excessive path/pixel budgets before browser XML `DOMParser` validation and sequential offscreen `<canvas>` PNG rasterization (`rasterizeScriptlessSvgToPngBlob`, `rasterizeScriptlessSvgBatchToPngs`).
  - `buildStoreZipBytes` / `sanitizeZipEntryName` / `crc32`: zero-dependency PKZIP Store (method 0) UTF-8 archive builder with traversal/Windows-reserved-name neutralization and full archive byte caps (distinct from governed server `CAP-14` bundles).
- **`PresentationStageChrome`** ([PresentationStageChrome.tsx](../apps/web/components/workspace/PresentationStageChrome.tsx)): Domain-neutral presentation stage for slide decks, storyboards, and interactive frames:
  - Props (`PresentationStageChromeProps`): `title`, `currentIndex`, `totalCount`, `currentStep?`, `totalSteps?`, `aspectRatio?` (default `16 / 9`), `items?: readonly PresentationStageItemMeta[]`, `activeNotes?`, `publicProjection?` (strips presenter notes completely for external views), `locale?: 'zh' | 'en'`, `watermarkOverlay?`, `headerActions?`, `onSelectIndex`, `onStepForward?`, `onStepBackward?`, `onExit?`, `children`.
  - Built-in keyboard shortcuts: `F` (fullscreen), `L` (laser pointer overlay), `N` (presenter notes drawer, disabled when `publicProjection` is `true`), `G` (overview grid), arrow keys / `Esc` navigation.
- **`qrSvg.ts` & `LocalQrHandoffModal`** ([qrSvg.ts](../apps/web/lib/workspace/qrSvg.ts), [LocalQrHandoffModal.tsx](../apps/web/components/workspace/LocalQrHandoffModal.tsx)):
  - `encodeQrMatrix(text)`: Pure-TypeScript zero-dependency ISO/IEC 18004 QR encoder (Byte mode, ECC Level M, Versions 1–10, up to 213 UTF-8 bytes).
  - `renderQrSvgString(text, options?: { quietZone?: number; fgColor?: string; bgColor?: string; sizePx?: number })`: Emits crisp inline `<svg>` paths 100% locally (ZERO third-party QR image services).
  - `isPrivateOrLocalHandoffHost(urlString)`: Detects non-routable local/private hosts (`localhost`, `.local`, `.localhost`, `.internal`, RFC1918 IPv4, RFC6598 CGNAT, loopback/ULA/link-local/IPv4-mapped IPv6).
  - `LocalQrHandoffModal` (`LocalQrHandoffModalProps`: `open`, `title`, `handoffUrl`, `expiresAtUnixSec`, `status`, `locale?`, `busy?`, `onClose`, `onRevoke?`, `onConfirm?`, `onDownloadZipFallback?`): Displays live TTL countdown, 4-state progress (`ready | handoff_issued | launch_requested | user_confirmed`, plus terminal `revoked | expired` — clearly marking `user_confirmed` as caller self-reported), one-click revocation, and automatic local/private host warning with governed ZIP download fallback (`CAP-14`).
- **`htmlCompileUtils.ts`** ([htmlCompileUtils.ts](../apps/web/lib/workspace/htmlCompileUtils.ts)): Shared `escHtml`, `utf8ByteLength`, `buildSafeDownloadableHtmlDocument` (escapes `<title>`), `copyDualMimeHtmlToClipboard`, `triggerTextFileDownload`, and `triggerBinaryFileDownload`. Always run independent final-artifact validation before clipboard copy or file download.

```tsx
import { PresentationStageChrome } from '@/components/workspace/PresentationStageChrome';
import { LocalQrHandoffModal } from '@/components/workspace/LocalQrHandoffModal';

// Mount domain slide view inside the shared 16:9 stage:
<PresentationStageChrome
  title="Quarterly Review"
  currentIndex={index}
  totalCount={slides.length}
  items={slides.map((s) => ({ id: s.id, title: s.title, notes: s.notes }))}
  publicProjection={isPublicShare}
  locale="en"
  onSelectIndex={setIndex}
>
  <MySlideCanvas slide={slides[index]} />
</PresentationStageChrome>;

// Pair with zero-CDN local QR modal + ZIP fallback for mobile handoff:
<LocalQrHandoffModal
  open={handoffOpen}
  title="Mobile Handoff"
  handoffUrl={handoffUrl}
  expiresAtUnixSec={expiresAt}
  status={handoffStatus}
  onClose={() => setHandoffOpen(false)}
  onRevoke={handleRevoke}
  onConfirm={handleUserConfirm}
  onDownloadZipFallback={handleDownloadZip}
/>;
```

---

## 6. Self-Describing Governed Extension Modules & External Governed Skill Catalog (`CAP-07`, `CAP-08`)

### Self-Describing Governed Extension Modules (`CAP-07`)

A governed extension module under `modules/<module_dir>/` or `VERONICA_EXTRA_MODULES_DIR` may declare four optional self-describing fields in `manifest.json` (sealed inside `manifest_digest`):

```json
{
  "format": "veronica-module-manifest-v1",
  "module_id": "my-governed-tool",
  "version": "0.1.0",
  "entrypoint": "module.py",
  "entrypoint_sha256": "sha256:<64-hex-sha256>",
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
  "manifest_digest": "sha256:<64-hex-sha256>"
}
```

**Fail-Closed Module Manifest Validation Rules**:

- Manifest file size `<= 64 KiB`, strict UTF-8, duplicate JSON keys rejected, non-finite numbers (`NaN`/`Infinity`) rejected.
- `description`: non-empty string `<= 512` chars, no NUL bytes.
- `side_effect_level`: one of `'read_only'`, `'bounded_write'`, `'external_side_effect'`.
- `annotations`: allowlisted `title` (`<= 128` chars) and strict boolean hints (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`).
- `input_schema`: root `type: "object"`, canonical UTF-8 size `<= 16 KiB`, max depth `8`, max nodes `256`, allowlisted JSON Schema keywords only (no `$ref`, `$defs`, remote references, or arbitrary extension keywords).
- Validated descriptors are consumed uniformly by MCP (`tools/list`, respecting MCP protocol version annotation rules), ordinary Agent tool loops, Session Agent turns, and Streaming Session Agent turns — strictly for admitted `active` modules permitted by RBAC and tenant/app capability entitlements.

### External Governed Declarative Skill Catalog (`CAP-08`)

Veronica ships 5 built-in declarative skills under `extensions/skills/` (`deep-research`, `frontend-design`, `data-analysis-viz`, `ppt-generation`, `document-export`). To add downstream or vertical declarative skills without modifying the built-in catalog, configure an external catalog (`src/veronica/external_skills.py`):

1. **Opt-In Environment Variables (Independent Trust Anchor Required)**:
   - `VERONICA_EXTRA_SKILLS_DIR`: Path to your external skill catalog root directory.
   - `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`: **Mandatory** exact 64-hex lowercase SHA-256 digest of `<VERONICA_EXTRA_SKILLS_DIR>/registry.json`. Missing or malformed digests fail closed with `external-skill-catalog-digest-required`; a `registry.json` whose SHA-256 does not match the deployment anchor fails closed with `untrusted-external-skill-registry`.
2. **Directory Structure & `registry.json` (`veronica-external-skill-catalog-v1`)**:

```text
my-skills/
├── registry.json
└── ext.acme.slide-story/
    ├── manifest.json
    ├── SKILL.md
    └── template.md
```

```json
{
  "format": "veronica-external-skill-catalog-v1",
  "revoked_revisions": [],
  "skills": {
    "ext.acme.slide-story": {
      "version": "1.0.0",
      "description": "Draft a structured presentation narrative with verified outputs.",
      "requires": ["present_files", "sandbox_write_file"],
      "files": {
        "manifest.json": [320, "<64-hex-sha256-of-manifest>"],
        "SKILL.md": [1024, "<64-hex-sha256-of-skill-md>"],
        "template.md": [480, "<64-hex-sha256-of-template-md>"]
      }
    }
  }
}
```

3. **Strict Supply-Chain & Governance Invariants**:
   - **Mandatory Namespace**: Every external skill name must match `^ext\.[a-z0-9][a-z0-9_-]{1,23}\.[a-z0-9][a-z0-9_-]{1,31}$` so built-in skills can never be shadowed.
   - **Required Package Files & Caps**: Each skill directory must contain `manifest.json`, `SKILL.md`, and `template.md`; `registry.json <= 256 KiB`, every package file `<= 1 MiB`, max `128` external skills per catalog. No code is ever executed from skill packages.
   - **Atomic `O_NOFOLLOW` + `dir_fd` Loading**: The loader walks every path component with `O_NOFOLLOW | O_DIRECTORY`, pins a single root FD across `registry.json` and package reads, and enforces `O_NONBLOCK` regular-file reads with byte-length and SHA-256 verification (`external-skill-symlink-rejected`, `external-skill-non-regular-file`, `skill-digest-mismatch`).
   - **Explicit Entitlement Allowlist (Default-Deny in Compat Mode)**: External skills are NEVER implicitly granted in compatibility mode; tenants/apps must explicitly list the skill name in `allowed_skill_packages`.
   - **Revocation & Publication-Time Drift Runbook**: To revoke a compromised skill revision, add its 64-hex `skill_revision` digest to `revoked_revisions` in `registry.json`, recompute the `registry.json` SHA-256, and update `VERONICA_EXTRA_SKILLS_CATALOG_DIGEST`:
     - **Discovery**: silently omits revisions present in `revoked_revisions`.
     - **Activation (`package`)**: rejects revoked revisions with `external-skill-revision-revoked` and corrupted package files with `skill-digest-mismatch`.
     - **Publication (`validate_set`)**: reloads the catalog pinned to the activated revision's original `catalog_digest` (so an on-disk `registry.json` change fails first with `untrusted-external-skill-registry`; catalog/revision drift or revocation fails with `external-skill-catalog-drift`, `external-skill-revision-drift`, or `external-skill-revision-revoked`) and enforces the closed output set declared in `manifest.json` (`unexpected-skill-output`).

---

## 7. Provisional Deliveries, Stream Mode, Governed ZIP Export & Isolated Media Handoff (`CAP-06`, `CAP-11`, `CAP-14`)

### Provisional Deliveries (`CAP-06`) & Stream Mode (`CAP-11`)

- **Provisional Deliveries (`CAP-06`)**: In-turn `artifact_published` and `artifact_status_changed` SSE events update `liveDeliveries.ts` (`published_pending -> awaiting_catalog -> confirmed | unavailable -> removed`), scoped by `(tenantId, principalId, sessionId, appId, branchLeafId, bindingRev, authGen)` and `runId`, so panels display mid-turn progress without bypassing authoritative `artifacts.ts` `currentDeliveries()` catalog verification.
- **Stream Mode (`CAP-11`)**: `turn_start`, `turn_end`, and `agent_end` expose real adapter-reported `stream_mode` (`'incremental'`, `'buffered_fallback'`, or `'unknown'`), stored per session and projected to plugins via `host.view.streamMode`.

### Governed Multi-Artifact ZIP Bundle (`CAP-14`)

`POST /v1/tenants/{tenant_id}/agent/sessions/{session_id}/artifacts/bundle.zip` builds a deterministic ZIP archive exclusively from verified active-branch `ArtifactDelivery` revisions (`src/veronica/artifact_bundle.py`):

```json
{
  "revision_ids": ["rev_01", "rev_02"],
  "bundle_name": "campaign-assets",
  "companion_text": "Caption and notes for review.",
  "companion_filename": "README.md",
  "include_manifest": true
}
```

- **Hard Caps & Safety**: `1`–`32` revision IDs, `<= 16 MiB` per file, `<= 32 MiB` uncompressed total, `<= 36 MiB` final ZIP output, optional `companion_text <= 64 KiB` with `companion_filename` suffix allowlisted to `.txt` / `.md` / `.json`.
- **Archive Hygiene**: Neutralizes zip-slip paths, strips path traversal/control characters, prefixes Windows reserved device stems including multi-extension forms (`CON.notes.txt` -> `file_CON.notes.txt`), and when `include_manifest: true` emits `manifest.json` (`format: "veronica-artifact-bundle-v1"`) while omitting internal tenant, principal, session, and revision IDs.
- **Error Codes**: `400` (`artifact-bundle-invalid-*`, `artifact-bundle-duplicate-revision-id`, `artifact-bundle-unsupported-companion-suffix`, `artifact-bundle-reserved-companion-filename`), `404` (`artifact-bundle-revision-unavailable:<rev>`), `413` (`artifact-bundle-file-too-large`, `artifact-bundle-total-size-exceeded`, `artifact-bundle-output-too-large`, `artifact-bundle-companion-text-too-large`), `429` (`artifact-bundle-busy`).

### Isolated External Public Media Handoff (`CAP-14`)

For transferring verified PNG/JPEG assets and optional plain-text captions to an external mobile device (e.g., via `LocalQrHandoffModal`) under strict outbound governance (`src/veronica/media_handoff.py`, `src/veronica/handoff_http_router.py`):

| Surface | Method & Path | Auth & Headers | Purpose |
| :--- | :--- | :--- | :--- |
| Tenant API | `GET /v1/tenants/{tid}/agent/sessions/{sid}/handoffs` | Tenant Sig v2 + RBAC | List active/historical session handoffs |
| Tenant API | `POST /v1/tenants/{tid}/agent/sessions/{sid}/handoffs` | Tenant Sig v2 + RBAC (+ mandatory `action_approval` when `VERONICA_REQUIRE_HANDOFF_ACTION_APPROVAL=1`) | Create handoff (`revision_ids` 1–18, optional `title <= 160`, `plain_text <= 16384`, `ttl_seconds` 60–1800) |
| Tenant API | `POST /v1/tenants/{tid}/agent/sessions/{sid}/handoffs/{handoff_id}/revoke` | Tenant Sig v2 + RBAC | Immediately revoke handoff and invalidate all issued media caps |
| Tenant API | `POST /v1/tenants/{tid}/agent/sessions/{sid}/handoffs/{handoff_id}/confirm` | Tenant Sig v2 + RBAC | Record caller self-reported completion (`user_confirmed`; never third-party proof) |
| Public Backend | `GET /v1/public/handoff/{token}` | BFF Sig v2 + `X-Veronica-Handoff-Access: public` | Fetch redacted public metadata (no tenant/session/principal/revision IDs) |
| Public Backend | `POST /v1/public/handoff/{token}/prepare` | BFF Sig v2 + `X-Veronica-Handoff-Access: public` | Mint short-lived per-slot media caps (`<= 300s`, bounded by parent TTL & prepare budget) |
| Public Backend | `GET\|HEAD /v1/public/handoff/media/{cap}/{filename}` | BFF Sig v2 + `X-Veronica-Handoff-Access: public` (+ optional single `Range`) | Stream verified PNG/JPEG bytes (`200`/`206`/`416`, `HEAD` non-debit, `Cross-Origin-Resource-Policy: cross-origin`) |
| Web Studio BFF & Page | `/api/handoff/[token]`, `/api/handoff/[token]/prepare`, `/api/handoff/media/[cap]/[filename]`, `/p/[token]` | Public read-only token URL; disjoint response headers on `/p/:path*` | Mobile-friendly transfer landing page with `Referrer-Policy: no-referrer`, `Cache-Control: no-store, private`, `X-Robots-Tag: noindex, nofollow` |

**Mandatory `TenantPreviewPolicy` Gate (Default-Closed)**:
- **Creation & Live Public Access Checks** (evaluated at creation AND re-checked live on metadata fetch, `prepare`, and media fetch):
  - Active tenant lifecycle (`403 handoff-tenant-inactive` when suspended/archived)
  - External sharing enabled (`handoff-policy-external-share-disabled`)
  - Public links enabled (`handoff-policy-public-link-disabled`)
  - Download enabled (`handoff-policy-download-disabled`)
  - Image preview & image download enabled (`handoff-policy-image-preview-disabled`, `handoff-policy-image-download-disabled`)
  - Raw export not blocked by mandatory watermark policy (`handoff-policy-watermark-blocks-raw-export`)
  - Live per-file and total size ceilings under `TenantPreviewPolicy` (`403 handoff-policy-file-size-exceeded`, `403 handoff-policy-total-size-exceeded`)
- **Creation-Time TTL Bound**: Requested `ttl_seconds` must fit within the policy maximum at creation time (`handoff-ttl-exceeds-policy-limit`). Lowering the tenant TTL cap later does **not** retroactively shorten already-issued handoffs (revoke explicitly via `POST .../revoke` to terminate early).

**Hard Budgets & Media Verification**:
- Allowed formats: **PNG and JPEG only**, verified by magic bytes (`415 handoff-unsupported-media-type`, `422 handoff-media-magic-mismatch`).
- Size & budget caps: `1`–`18` slots, `<= 16 MiB` per slot, `<= 64 MiB` total source bytes, `<= 128 MiB` total egress cap (`429 handoff-egress-budget-exhausted`), max `12` GET fetches per slot (`429 handoff-slot-fetch-budget-exhausted`), max `5` prepares per handoff (`429 handoff-prepare-budget-exhausted`), TTL `60`–`1800s` (default `900s`), media cap TTL `<= 300s`.
- Shared Active Quota & Erasure: Shares the `32` active external share/handoff ceiling atomically with `PreviewShareService` on single-node runtimes (`403 handoff-active-quota-exceeded`). Session erasure immediately denies access to all handoffs and media caps for that session — returning `404` (`handoff-not-found` / `handoff-media-not-found`) once purged from the store, or `410` (`handoff-session-erased`) when a live session-erasure check intercepts an existing record.

---

## 8. Required Companion `README.md` for Official Plugin Packs

Every official optional plugin pack under `apps/web/plugins/<pack>/` (registered in `apps/web/plugins/packs/catalog.ts`) **must** include a companion `README.md` (and optional `README.zh-CN.md`) covering:

1. **Pack / Plugin Identity & Enablement**: pack ID, skill/panel/renderer IDs, build-time `VITE_VERONICA_PLUGIN_PACKS` opt-in (with legacy `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` fallback), and runtime RBAC / `capabilityUiPolicy` gating.
2. **Consumed Platform Capabilities**: explicit `CAP-*` list proving the plugin reuses platform primitives instead of duplicating infrastructure.
3. **Directory Layout & Protocol**: file map, structured stream / AST schema overview, and domain safety invariants.
4. **Verification Commands & Honest Boundaries**: exact automated test/build commands plus any manual operator QA boundaries.

Reference examples: [apps/web/plugins/wechat/README.md](../apps/web/plugins/wechat/README.md) ([中文](../apps/web/plugins/wechat/README.zh-CN.md)) and [apps/web/plugins/xiaohongshu/README.md](../apps/web/plugins/xiaohongshu/README.md) ([中文](../apps/web/plugins/xiaohongshu/README.zh-CN.md)). Compliance (presence, relative link resolution, and human-doc hygiene) is enforced automatically in CI by [test_platform_foundation_sync.py](../tests/integration/test_platform_foundation_sync.py).
