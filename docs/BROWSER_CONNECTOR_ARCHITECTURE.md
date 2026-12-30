<p align="right"><a href="BROWSER_CONNECTOR_ARCHITECTURE.md"><strong>English</strong></a> · <a href="BROWSER_CONNECTOR_ARCHITECTURE.zh-CN.md">简体中文</a></p>

# Unified Two-Mode Browser & Local Browser Connector Architecture

This document defines Veronica's **Unified Two-Mode Browser Architecture** and submits a [PLATFORM_REQUIREMENT_INTAKE.md](PLATFORM_REQUIREMENT_INTAKE.md)-aligned Platform Capability Gap Proposal for connecting a hardened client-side browser extension (`shell-echo/browser-client-monorepo`, Chrome/Edge Manifest V3) to Veronica's governed runtime without weakening any existing sandbox, BFF, CSRF, egress, HITL, or verified session erasure and privacy isolation invariant.

> **Honesty & Implementation Status Boundary**
>
> - **Implemented today (Mode 1 + Opt-In BFF Channel Foundation)**: Veronica already ships governed server-side sandbox browsing and live human takeover under `CAP-10` (`partial`): `veronica.sandbox.browser@1.0.0/browser-semantic-v1`, `veronica.sandbox.observation@1.0.0/observation-v1`, `veronica.sandbox.takeover@1.0.0/takeover-v1`, `veronica.sandbox.recording@1.0.0/recording-v1` ([sandbox_contract.py](../src/veronica/sandbox_contract.py)), [sandbox_browser_cdp.py](../src/veronica/adapters/sandbox_browser_cdp.py), [sandbox_interaction.py](../src/veronica/sandbox_interaction.py), [computer_service.py](../src/veronica/computer_service.py), and [ComputerLiveViewer.tsx](../apps/web/components/workspace/ComputerLiveViewer.tsx), alongside the default-off opt-in BFF `/api/connector/*` security channel foundation ([connectorChannel.ts](../apps/web/server/standalone/connectorChannel.ts), enforcing strict 32-char extension-ID pinning, timing-safe HMAC Bearer verification, revocation registry, and fail-closed `501 connector-upstream-not-configured` placeholders for `/events` and `/actions`).
> - **Proposed specification (Mode 2 Backend Port & MV3 Client)**: The backend vendor-neutral capability contract port `veronica.client.browser_connector@1.0.0/mv3-agent-v1`, wiring `/api/connector/{events,actions}` to upstream Veronica execution routes, and the MV3 extension client described below remain a **design specification and platform intake proposal** — they are **not yet implemented** in this repository.
> - **Governance & trust-boundary classification**: Any future Mode 2 port carries explicit `experimental` classification (`application_internal_prototype`, `prototype_only=true`, `production_approved=false`) until formal capability-contract qualification and production release freeze approval. An untrusted user browser is **never** conflated with an isolated server-side container or microVM sandbox.

---

## 1. Unified Two-Mode Browser Model

Enterprise and developer agents require two fundamentally different browser execution models that must never be collapsed into one trust boundary:

| Dimension | Mode 1: Cloud / Sandbox Browser (Implemented Today, `CAP-10`) | Mode 2: Local User-Browser Connector (Proposed Specification) |
| :--- | :--- | :--- |
| **Execution Host** | Isolated server-side container / microVM (`shell-echo/sandbox` or admitted third-party sandbox provider) | User's own Chrome / Edge desktop browser via hardened MV3 Extension (`shell-echo/browser-client-monorepo`) |
| **Capability Contract Port Identity** | `veronica.sandbox.browser@1.0.0/browser-semantic-v1` (`internal`) + `observation` / `takeover` / `recording` | `veronica.client.browser_connector@1.0.0/mv3-agent-v1` (`experimental`, proposed) |
| **Trust Boundary** | Server-enforced container isolation, egress allowlist, isolated filesystem | **Untrusted client-side host**; self-claims are diagnostic only and cannot enlarge server permissions or imply container isolation |
| **User Cookies & Sessions** | Ephemeral sandbox profile; requires explicit human login during takeover | **Never leave Chrome**; operates directly inside user-approved tabs with split-incognito isolation |
| **Live Viewport & Takeover** | `ComputerLiveViewer.tsx` (`product-rfb.v1` / WebRTC) with exclusive `control_lease_id` + `control_fence` hot-switching | **Native**: user watches their real browser tab beside the Side Panel and has one-click `control.pause` / `control.revokeAll` |
| **Primary Use Cases** | Unattended web research, automated QA against staging/public URLs, reproducible artifact capture, isolated downloads | Authenticated enterprise SaaS operations, intranet portals, human-in-the-loop form/document workflows where exporting cookies is unacceptable |

```mermaid
flowchart TD
    CORE["Veronica Python ASGI Core (Capability Contracts / Grants / HITL / Audit Trail / Verified Erasure)"]

    subgraph Mode1["Mode 1: Cloud Sandbox Browser (Implemented - CAP-10)"]
        SBX_AD["Sandbox Boundary & Computer Service"]
        SBX_VM["Isolated Sandbox Container / MicroVM (CDP + RFB / WebRTC)"]
        LIVE["Studio ComputerLiveViewer (control_lease_id + control_fence)"]
        CORE -->|"Sig v2 / Governed Tools"| SBX_AD
        SBX_AD --> SBX_VM
        LIVE -.->|"Single-Use connection_ticket"| SBX_VM
    end

    subgraph Mode2["Mode 2: Local User-Browser Connector (Proposed - Experimental Port)"]
        BFF_CONN["BFF Opt-In /api/connector/* (OIDC PKCE Bearer + BFF_ALLOWED_EXTENSION_IDS)"]
        SIDEPANEL["Path 2A: MV3 Extension Side Panel (ui context, sidepanel.html)"]
        LOCAL_MCP["Path 2B: Local Opt-In Native MCP Adapter (stdio, createMcpBrowserAgentServer)"]
        NATIVE_HOST["Native Messaging Host (createNativeHostPort, 4-byte LE JSON)"]
        SW["MV3 Service Worker Broker (sites.allow, documentId grants, rate limits)"]
        DOM["Isolated-World DOM Agent (mountDomPageAgent + page-policy)"]
        CORE -->|"Sig v2"| BFF_CONN
        BFF_CONN <-->|"HTTPS + SSE/Stream (Bearer in chrome.storage.session)"| SIDEPANEL
        SIDEPANEL -->|"chromeTransport()"| SW
        CORE -.->|"Opt-In Local Self-Hosted Only"| LOCAL_MCP
        LOCAL_MCP -->|"stdio JSON-RPC"| NATIVE_HOST
        NATIVE_HOST -->|"broker.attachNative (nativeHosts allowlist)"| SW
        SW -->|"User-Approved Tabs Only"| DOM
    end
```

### 1.1 Why Hybrid Integration (Dedicated MV3 Extension Client) Over Monorepo Replacement

Evaluating `shell-echo/browser-client-monorepo` confirms that it provides a hardened MV3 browser automation foundation (`apps/extension`, zero-runtime-dep `@browser-client/browser-agent`, and `@browser-client/extension-sdk`) while deliberately omitting any server BFF, RFB/WebRTC streaming, CDP debugger, or arbitrary script eval. Conversely, its `packages/ui` targets `@base-ui/react` (21 primitives) rather than Veronica's Radix UI component system (28+ primitives plus Monaco, xterm, Mermaid, PreviewHost, and ComputerLiveViewer).

Therefore, Veronica adopts a **Hybrid Integration Model**:
- Veronica keeps its Python-first zero-dependency kernel and Radix-based web workspace/control-plane ownership intact.
- Mode 2 derives a dedicated MV3 Browser Connector extension client from `shell-echo/browser-client-monorepo` (`apps/extension` + `@browser-client/browser-agent` + `@browser-client/extension-sdk`, removing unused `web`/`admin` template apps) and consumes the frozen `apiVersion: 1` contract and SHA-256 verified SDK release bundles (`release-manifest.json` + `SHA256SUMS.txt`).

---

## 2. Vendor-Neutral Capability Port, Broker Scoping & Three-Layer Trust Boundary

### 2.1 Honest Capability Contract Port Identity

Mode 2 must register as a distinct vendor-neutral capability contract port separate from `veronica.sandbox.browser`:

- **Canonical Ref**: `veronica.client.browser_connector@1.0.0/mv3-agent-v1`
- **Classification**: `experimental` (default-disabled; requires explicit platform/tenant entitlement and RBAC admission; never promotes `production_approved` or implies Kernel-v1 freeze)
- **Three-Layer Trust Boundary (per [SANDBOX_PROVIDERS.zh-CN.md](SANDBOX_PROVIDERS.zh-CN.md) §7.3)**:
  1. **Client / Extension Self-Claims** (reported extension version, declared capabilities, tab titles): strictly discovery and diagnostic metadata; **never** allowed to widen Veronica RBAC, bypass tenant entitlements, or claim server-side network/container isolation.
  2. **Controlled Verification Evidence**: protocol version negotiation, pinned extension ID allowlisting, OIDC PKCE bearer binding, and schema validation.
  3. **Trusted Control Boundary Evidence**: Veronica server-side RBAC, `CAP-03` (Session Action & HITL) approval records, operation intent/dispatch ledger, and tamper-evident hash-chained audit entries.

### 2.2 Critical `@browser-client/extension-sdk` Broker Scoping Constraint

In `@browser-client/extension-sdk` (`broker.mts`), sessions are strictly partitioned into three trust contexts:

| Broker Context | Transport Source | Cross-Origin Multi-Tab Control | `editor.*` Capabilities | Implication for Veronica |
| :--- | :--- | :--- | :--- | :--- |
| **`web`** | External web page calling `chromeTransport(extensionId)` | **Forbidden** (strictly document-scoped to the webpage's own approved origin) | Allowed on approved origin | A standard Veronica Studio browser tab **cannot** open, list, focus, or operate arbitrary third-party tabs directly |
| **`ui`** | Packaged MV3 Extension **Side Panel** / Popup / Options (`sidepanel.html`) | **Allowed** on user-approved sites (`sites.allow` + `optional_host_permissions`) | Not exposed in `ui` context | **Default cloud/enterprise transport (Path 2A)** |
| **`native`** | External Native Messaging Host (`broker.attachNative` + exact `nativeHosts` allowlist) | **Allowed** on user-approved sites (`sites.allow` + `optional_host_permissions`) | Not exposed in `native` context | **Opt-in local CLI / desktop / self-hosted transport (Path 2B)** |

Because `web` sessions cannot perform cross-origin browsing, Mode 2 intentionally provides **Path 2A (Side Panel)** for cloud/enterprise Veronica deployments and **Path 2B (Native Messaging -> MCP)** for opt-in local/self-hosted workflows.

---

## 3. Transport Topology 2A: Chrome/Edge MV3 Side Panel + Opt-In `/api/connector/*` (Cloud/Enterprise Default)

### 3.1 Why Existing Studio `/api/*` Cookies and `<iframe>` Embedding Are Rejected

Verified against Veronica's current BFF security controls:

1. **Cookie & CSRF Rejection**: `apps/web/server/auth/session.ts` issues `HttpOnly; SameSite=Lax; Secure` cookies (dropped by browsers on cross-site `chrome-extension://<ext-id>` POST/SSE calls), and `verifySameOrigin` strictly rejects any non-`http:`/`https:` or cross-origin `Origin` header (`403 csrf-origin-invalid` / `csrf-origin-mismatch`).
2. **Framing Blocked & Defeats `ui` Context**: `apps/web/server/standalone/securityHeaders.ts` enforces `X-Frame-Options: DENY` and `apps/web/lib/security/csp.ts` sets `frame-ancestors 'none'`. Relaxing framing would introduce clickjacking risk **and** would run Studio inside an `<iframe>` as a **`web` context** rather than an extension **`ui` context**, which `broker.mts` still blocks from cross-origin tab control.

### 3.2 Dedicated Opt-In `/api/connector/*` Channel Design

Path 2A preserves **100% of existing Studio security headers and cookie semantics** (`SameSite=Lax`, `verifySameOrigin`, `X-Frame-Options: DENY`, `frame-ancestors 'none'` remain completely untouched on all Studio routes) by introducing a strictly isolated, default-disabled `/api/connector/*` channel on the BFF:

- **Default-Off Extension Origin Pinning (`BFF_ALLOWED_EXTENSION_IDS`)**:
  - Disabled unless the operator explicitly configures `BFF_ALLOWED_EXTENSION_IDS` (comma-separated list of exact Chrome/Edge extension IDs).
  - BFF validates `Origin === chrome-extension://<pinned-id>` and emits exact-origin CORS headers (`Access-Control-Allow-Origin: chrome-extension://<pinned-id>`, `Vary: Origin`, `Access-Control-Allow-Headers: Authorization, Content-Type`) **exclusively** on `/api/connector/*` — never wildcards (`*`), never credentials cookies, and never exposed on `/api/tenant/*`, `/api/platform/*`, or `/api/auth/*`.
- **OIDC PKCE Bearer Authentication (Zero Ambient Cookies, Zero CSRF Surface)**:
  - The MV3 Side Panel authenticates via OAuth/OIDC Authorization Code + PKCE (`chrome.identity.launchWebAuthFlow` or a short-lived BFF authorization-code handoff) and receives a short-lived Connector Bearer token.
  - The token is stored **exclusively in `chrome.storage.session`** (memory-only, cleared when the browser closes, never written to `localStorage` or `chrome.storage.local`). Because requests authenticate strictly with `Authorization: Bearer <token>` and never rely on ambient cookies, there is no `SameSite=None` downgrade and no ambient-cookie CSRF vector.
  - On the BFF, every Connector token is cryptographically bound to `(tenant_id, principal_id, ext_id, policy_version, connector_epoch)` and translated server-side into `X-Veronica-Sig-Version: 2` upstream calls.
- **Immediate Revocation & Active Stream Termination**:
  - Any RBAC `policy_version` rotation, logout, tenant suspension (`423`), tenant archival (`410`), extension kill-switch (`control.revokeAll`), or verified session erasure immediately invalidates the Connector token and actively closes all open `/api/connector/*` SSE/streaming connections.
- **Cloud-Friendly Outbound Topology**:
  - Because the Side Panel initiates outbound HTTPS/SSE connections to the BFF, cloud-hosted Veronica never needs inbound access to a user's workstation and never touches Veronica's `mcp_client_boundary.py` private-host egress blocks.

---

## 4. Transport Topology 2B: Local Native Messaging -> MCP Bridge (Opt-In Local / Desktop)

For local CLI agents, desktop developer workflows, or self-hosted single-user deployments operating on the same workstation as Chrome/Edge:

1. The MV3 Extension enables the opt-in `nativeMessaging` permission and registers an exact `nativeHosts` allowlist via `broker.attachNative` (`@browser-client/extension-sdk`).
2. A local Native Messaging Host wraps the 4-byte little-endian framed JSON protocol (`createNativeHostPort` / `nativeMessagingTransport`) and exposes the dependency-free JSON-RPC 2.0 MCP server from `@browser-client/browser-agent` (`createMcpBrowserAgentServer`, enforcing 128 KiB request / 144 KiB response bounds and automatically splitting `browser_page_observe` viewport captures into native MCP `image` + `text` content blocks).
3. **Preserving `SafeEgressPolicy` & `mcp_client_boundary.py` Invariants**:
   - Veronica's remote HTTP MCP client (`src/veronica/adapters/mcp_client_boundary.py`) intentionally enforces `SafeEgressPolicy` + `PinnedEgressHttpClient` (`mcp-endpoint-private-host-forbidden`, blocking loopback and private networks) and defaults to `require_read_only=True`.
   - Path 2B **must never** weaken `SafeEgressPolicy` or poke loopback holes in remote HTTP MCP egress. Instead, any future Veronica integration with Path 2B must live behind a dedicated, explicitly operator-opted-in local `stdio` connector adapter bound to an allowlisted host manifest, explicit RBAC permissions, and explicit write-enablement policy.

---

## 5. Governance, Security, Dual-Gate HITL & `outcome_unknown` Parity

### 5.1 Capability Mapping & Fine-Grained RBAC

The 16 `@browser-client/browser-agent` (`apiVersion: 1`) capabilities partition cleanly into read-only observation vs. state-mutating actions:

| Capability Group | `@browser-client/browser-agent` Methods | Proposed Veronica RBAC Permission | Default Gate |
| :--- | :--- | :--- | :--- |
| **Read / Observe** | `workspace.read`, `page.read`, `page.observe`, `page.wait`, `tabs.read` | `browser_connector:observe` | Allowed after extension `sites.allow` grant (responses wrapped as untrusted content) |
| **Mutate / Navigate / Tab Control** | `page.click`, `page.scroll`, `page.type`, `page.keypress`, `page.navigate`, `tabs.control` | `browser_connector:observe` + `browser_connector:act` | **Dual-Gate HITL required** for high-impact actions (`confirm: true` stamped only after Veronica approval) |
| **Structured Editor (`web`-context only)** | `editor.state.read`, `editor.selection.read`, `editor.content.read`, `editor.content.insert`, `editor.content.replace` | `browser_connector:observe` (reads) / `browser_connector:act` (writes) | In-extension `editor.write.decide` approval preview + Veronica HITL gate; unavailable in `ui`/`native` contexts unless future SDK expands scope |

### 5.2 Defense-in-Depth Dual-Gate HITL

Every high-impact browser mutation passes **two independent approval boundaries**:

1. **Gate 1 — Veronica Server & BFF Policy**: Mutating browser connector tools are mapped into Veronica's HITL policy (`apps/web/studio.policy.ts` and backend `CAP-03` `action_approval` with one-time SHA-256 `approval_token` and optional SoD). Veronica refuses to dispatch the tool call—and never sets `confirm: true` in the agent call payload—until approval is verified.
2. **Gate 2 — MV3 Extension Local Consent & Kill-Switch**: Independently of Veronica, the MV3 Extension enforces per-origin `sites.allow` + `optional_host_permissions`, exact `(origin, tabId, documentId, incognito)` session grants in `chrome.storage.session` (maximum 1-hour lifetime, immediately invalidated on navigation or revocation), in-extension editor write approval (`editor.write.decide`), and an always-visible one-click `control.pause` / `control.revokeAll` kill-switch in the Side Panel and Popup.

### 5.3 Privacy, Sensitive-Field Suppression & Untrusted Content Isolation

- **Zero Cookie Export**: Browser cookies, IndexedDB, and site authentication tokens remain strictly inside Chrome/Edge.
- **Extension-Side Privacy Policy (`page-policy`)**: Suppresses password, OTP, payment card, and secret inputs from snapshots, waits, and actions; suppresses viewport screenshots whenever sensitive fields or top-frame `<iframe>` elements are detected; enforces Shadow DOM depth limit (8), WeakRef snapshot refs, split-incognito grant separation (`regular` vs `private`), and local rate/size bounds (128 KiB frame, depth 12, 4096 nodes, 8 in-flight/connection, JPEG viewport capture capped at 1280 px and 100k chars).
- **Veronica Untrusted-Content & Redaction Envelope**: Every DOM text extract, URL, accessibility snapshot, and screenshot returned from Mode 2 is tagged `untrusted_content: true` and passes through Veronica's existing secret-redaction filter before entering model context.

### 5.4 `outcome_unknown` Fencing & Anti-Replay Discipline

`@browser-client/extension-sdk` explicitly forbids automatic replay on ambiguous outcomes (`TIMEOUT`, `DISCONNECTED`, `EDITOR_RESULT_UNKNOWN`, signaled via `classifyBridgeError().requiresReread === true`). Veronica aligns this directly with its observability and dispatch reconciliation discipline ([SANDBOX_PROVIDERS.zh-CN.md](SANDBOX_PROVIDERS.zh-CN.md) §5.2):

- Every dispatched browser operation persists an intent record binding `(tenant_id, session_id, op_id, args_digest, connector_epoch)` before dispatch.
- If the extension disconnects, pauses (`PAUSED` / `DISCONNECTED`), times out, or returns `EDITOR_RESULT_UNKNOWN`, Veronica transitions the operation to `outcome_unknown`, freezes conflicting writes on the same scope, **strictly forbids automatic retry or silent re-dispatch**, and requires a fresh `page.observe` plus explicit reconciled disposition before continuing.

### 5.5 Tamper-Evident Audit Trail & Verified Session Erasure

- **Safe Diagnostic Telemetry**: The extension's `createClient({ onDiagnostic })` callback emits only connection state, worker epoch, method name, canonical outcome code (from the 38 `browserAgentErrorCodes`), and duration — guaranteed free of page HTML, screenshots, URLs, or form values.
- **Control-Plane Audit Ledger**: Veronica records tool-call argument digests, HITL approval IDs, `connector_epoch`, target origin (redacted per tenant audit policy), and outcome codes in its hash-chained audit trail.
- **Ephemeral Screenshots & Verified Session Erasure**: Raw viewport screenshots are ephemeral by default (never persisted by `extension-sdk`). If a user or workflow explicitly saves a screenshot as a session artifact, it enters Veronica's governed artifact lifecycle and is wiped atomically behind verified session erasure barriers (`sqlite-secure-delete-and-wal-checkpoint` / compliance erasure).

---

## 6. Formal Platform Capability Gap Proposal (`PLATFORM_REQUIREMENT_INTAKE.md`)

The following proposal conforms verbatim to [PLATFORM_REQUIREMENT_INTAKE.md](PLATFORM_REQUIREMENT_INTAKE.md) Step 3 for cross-team review before any implementation begins:

### Platform Capability Gap Proposal

- **Requesting Domain(s)**:
  1. Primary consumer: Governed Enterprise Web-Operations Agents (operating authenticated internal SaaS portals, CRM/ERP consoles, and web workflows inside a user's existing browser session without exporting session cookies).
  2. Secondary generic consumer: Self-Hosted Developer & QA Agents (running interactive browser verification against authenticated staging portals or local dev servers via local CLI / desktop workflows).
- **Target CAP ID**: Extend `CAP-10` (with a new client-side browser connector track) or allocate a dedicated `CAP-15` (**Local User-Browser Connector Port & Opt-In Extension Channel**), optionally feeding future visual-overlay contracts under `CAP-12` (`planned`).
- **Why Existing Primitives Cannot Serve It**:
  - [sandbox_contract.py](../src/veronica/sandbox_contract.py) (`veronica.sandbox.browser@1.0.0/browser-semantic-v1`) and [sandbox_browser_cdp.py](../src/veronica/adapters/sandbox_browser_cdp.py) model server-side isolated container/microVM browsers; reusing that port for a user's local browser would violate the three-layer trust boundary in [SANDBOX_PROVIDERS.zh-CN.md](SANDBOX_PROVIDERS.zh-CN.md) §7.3.
  - [mcp_client_boundary.py](../src/veronica/adapters/mcp_client_boundary.py) intentionally rejects loopback/private hosts (`mcp-endpoint-private-host-forbidden`) and defaults to `require_read_only=True`, making remote HTTP MCP unsuitable for cloud-to-local user browsers without breaking `SafeEgressPolicy`.
  - [session.ts](../apps/web/server/auth/session.ts) (`SameSite=Lax` cookie + `verifySameOrigin` blocking `chrome-extension://`) and [securityHeaders.ts](../apps/web/server/standalone/securityHeaders.ts) (`X-Frame-Options: DENY`) rightly prevent an MV3 Side Panel from reusing Studio cookie routes or framing Studio, so an opt-in origin-pinned bearer channel (`/api/connector/*`, whose fail-closed foundation lives in [connectorChannel.ts](../apps/web/server/standalone/connectorChannel.ts)) is required.
- **Domain-Neutral Contract**:
  - **Port Ref**: `veronica.client.browser_connector@1.0.0/mv3-agent-v1`, classification `experimental`, execution guarantee `single_dispatch_attempt` (with mandatory `outcome_unknown` freeze & `page.observe` reconciliation; zero auto-replay).
  - **Inputs**: Scoped `(tenant_id, principal_id, session_id, connector_epoch, op_id, method, args_digest, approval_token?)` validated against the 16 `apiVersion: 1` neutral capability schemas (`workspace.read`, `page.*`, `tabs.*`).
  - **Outputs**: Bounded `untrusted_content: true` envelope containing structured DOM snapshot/text, optional ephemeral viewport image (capped per policy), canonical outcome status (`completed | failed | cancelled | outcome_unknown`), and zero-PII diagnostic metadata.
  - **Operation Lifecycle State Machine**:
    ```mermaid
    stateDiagram-v2
        [*] --> pending: Intent persisted (op_id, args_digest, connector_epoch)
        pending --> awaiting_hitl: Mutating capability requires Gate 1 HITL
        pending --> dispatched: Read-only capability authorized
        awaiting_hitl --> dispatched: Valid CAP-03 approval_token verified (confirm=true)
        awaiting_hitl --> cancelled: Rejected / cancelled / expired
        dispatched --> completed: Verified terminal response within bounds
        dispatched --> failed: Deterministic non-ambiguous bridge error
        dispatched --> outcome_unknown: TIMEOUT / DISCONNECTED / PAUSED / EDITOR_RESULT_UNKNOWN
        outcome_unknown --> reconciled: Fresh page.observe + governed disposition (no auto-replay)
        completed --> [*]
        failed --> [*]
        cancelled --> [*]
        reconciled --> [*]
    ```
  - **Failure Modes**: Extension not connected (`DISCONNECTED`), user kill-switch engaged (`PAUSED` / `REVOKED`), origin not allowed by user (`SITE_NOT_ALLOWED`), sensitive field/iframe screenshot suppression, payload/rate-limit cap exceeded, or RBAC/policy eviction (`401`/`403`).
- **Security, RBAC & Entitlement Boundary**:
  - Fine-grained RBAC permissions: `browser_connector:observe` and `browser_connector:act`, gated additionally by tenant/application capability entitlements (default-disabled).
  - Dual-gate HITL: Veronica `studio.policy.ts` + `CAP-03` `action_approval` before dispatch, plus MV3 extension `sites.allow` / `(origin, tabId, documentId, incognito)` grants / kill-switch.
  - BFF channel isolation: `/api/connector/*` default-disabled; enabled only via explicit `BFF_ALLOWED_EXTENSION_IDS`; OIDC PKCE short-lived Bearer tokens in `chrome.storage.session` only; existing Studio `SameSite=Lax`, `verifySameOrigin`, `X-Frame-Options: DENY`, `frame-ancestors 'none'`, and `SafeEgressPolicy` remain 100% unchanged.
  - Verified session erasure & privacy isolation: Active connector tokens and streams terminate immediately on session erasure or policy rotation; any artifact saved from a capture is cleared by verified session erasure barriers.
- **Honesty & Compatibility Impact**:
  - Zero impact on Python (`pyproject.toml`) or Go (`tools/witness_go/go.mod`) zero-external-dependency invariants; built-in governed extension module manifests, built-in 5 skills, and existing Mode 1 sandbox contracts remain completely unchanged.
  - Port classification stays `experimental` (`prototype_only=true`, `production_approved=false`) and is tracked in `tools/platform_foundation_registry.py` + `tests/integration/test_platform_foundation_sync.py` once implementation begins.
- **Acceptance Criteria**:
  1. **Unit & Contract Tests**: Port registration & classification checks, RBAC fail-closed checks, dual-gate HITL enforcement, `outcome_unknown` freeze & anti-replay state machine tests, untrusted-content & secret-redaction tests, and zero-PII diagnostic scrubbing.
  2. **Adversarial BFF Security Tests**: Verify `/api/connector/*` returns `403`/`404` when `BFF_ALLOWED_EXTENSION_IDS` is unset or mismatched; verify Studio `/api/tenant/*` & `/api/platform/*` still reject `chrome-extension://` origins and preserve `SameSite=Lax` + `X-Frame-Options: DENY`; verify immediate bearer/stream eviction on `policy_version` rotation, tenant suspension (`423`), archival (`410`), and verified session erasure; verify remote HTTP MCP `SafeEgressPolicy` still rejects loopback/private hosts.
  3. **Real Browser / MV3 E2E Verification**: Automated Playwright Chromium test loading the packaged MV3 Side Panel extension against a live BFF + Veronica runtime covering OIDC/token binding, `sites.allow` approval, `page.observe`, dual-gate HITL `page.click`, `control.pause` -> `outcome_unknown` fencing, and `control.revokeAll` immediate stream termination.

---

## 7. Related Guides

- [Web Developer Guide](WEB_DEVELOPER_GUIDE.md) ([简体中文](WEB_DEVELOPER_GUIDE.zh-CN.md)) — Web customization layers, BFF + SSE wire contract, UI layout stability invariants, and deployment topologies
- [Platform Requirement Intake](PLATFORM_REQUIREMENT_INTAKE.md) ([简体中文](PLATFORM_REQUIREMENT_INTAKE.zh-CN.md)) — intake protocol and redlines governing all new platform primitives
- [Platform Extension Foundation](PLATFORM_EXTENSION_FOUNDATION.md) ([简体中文](PLATFORM_EXTENSION_FOUNDATION.zh-CN.md)) — authoritative `CAP-01`–`CAP-14` capability ledger
- [Custom Sandbox Providers Proposal](SANDBOX_PROVIDERS.zh-CN.md) — execution reliability guarantees, §5.2 `outcome_unknown` reconciliation, and §7.3 three-layer trust boundary (Chinese)
- [Extension SDK Guide](EXTENSION_SDK_GUIDE.md) ([简体中文](EXTENSION_SDK_GUIDE.zh-CN.md)) — `CAP-03` server-side `action_approval` protocol and `StudioPluginHost` contracts
