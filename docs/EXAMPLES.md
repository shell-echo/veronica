<p align="right"><a href="EXAMPLES.md"><strong>English</strong></a> · <a href="EXAMPLES.zh-CN.md">简体中文</a></p>

# Live Demos & Runnable Examples

This guide shows what Veronica looks like when running and provides copy-pasteable, self-contained examples you can execute locally in seconds.

---

## 1. Visual Tour: Veronica Web Studio & Enterprise Control Plane

Run the one-command local bootstrap (requires **Node.js 26+ Active LTS** and **pnpm 12+**):

```bash
cd apps/web && pnpm install && pnpm bootstrap
# Full local experience with minimal-start composable sandbox, dynamic `office` capability & themed Collabora Office Studio:
node scripts/bootstrap.mjs --with-sandbox
```

### Governed Agent Workspace (`/workspace`)

![Veronica Web Studio Workspace](assets/studio-workspace.png)

What you are looking at:
- **Left Pane**: Tenant-scoped session manager (`acme / plat-admin`), BP03 grant selector with live remaining token balance, and one-click `BP03R2` cryptographic session erasure.
- **Center Pane**: Live SSE streaming conversation signed server-side via `X-Veronica-Sig-Version: 2`, rendering safe Markdown tables, syntax-highlighted code blocks, and one-click Artifact/Copy actions.
- **Right Pane**: Live **BP03 Budget Meter** (`35%` · `424 / 1200`), tabbed **Visual Branching Tree Graph** (`Fork / Switch` with CAS version control), **CSP-sandboxed HTML/SVG Artifacts Panel**, and **Tools / HITL Approval** audit log.

### Enterprise Platform & Tenant Control Plane (`/admin`)

![Veronica Enterprise Control Plane](assets/studio-control-plane.png)

What you are looking at:
- **Platform Plane (Sig v2 enforced)**: Tenant Registry & Lifecycle (`active` / `suspended` `423` / `archived` `410`), **Model Providers & Multi-Tenant Routing** (showing `deepseek-prod` with `VERONICA_LLM_KEY_DEEPSEEK: set` and live green probe `reachable=true status=200`, plus tenant-scoped keyless `ollama-local`), Dynamic RBAC Policies, `BP03R1` Budget Recovery & Freeze, and Hash-Chained Platform Audit Ledger.
- **Tenant Plane**: BP03 Agent Grants, B08 Governed Modules lifecycle (`admit` / `deprecate` / `revoke`), and Audit Snapshot exports.

---

## 2. Runnable Example 1: Governed OpenAI SSE + Budget Circuit Breaker + Erasure

Zero external dependencies — runs on pure Python 3.14+ standard library:

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_openai_sse_demo.py
```

Source: [examples/governed_openai_sse_demo.py](../examples/governed_openai_sse_demo.py)

Expected output highlights:

```text
=== 1. Tenant Admin (alice) issues BP03 Grant for Bob ===
HTTP 200: {"allowed_models": ["gpt-4o-mini"], "budget_token_limit": 120, ...}

=== 2. Bob runs governed OpenAI Chat Completions SSE stream ===
HTTP 200 (first 4 SSE lines):
  data: {"id":"chatcmpl-openai-gw-grant-demo-01-turn-0001","object":"chat.completion.chunk",...}
  data: {"id":"chatcmpl-openai-gw-grant-demo-01-turn-0001","choices":[{"delta":{"content":"[veronica-stub-llm:gpt-4o-mini]"}}]}
  ...

=== 3. Model allowlist violation fails closed (403) ===
HTTP 403: {"error": "agent-model-not-allowed:unapproved-model-xl"}

=== 4. Hard BP03R1 token budget circuit breaker fails closed (403) ===
HTTP 403: {"error": "agent-budget-exceeded"}

=== 5. Governed branching session + BP03R2 v2 cryptographic erasure ===
HTTP 200: {"deletion_state": "deleted", "erasure_guarantee": "sqlite-secure-delete-and-wal-checkpoint", "erasure_proof_version": 2, ...}

=== 6. Read-only Auditor (carol) exports & offline-verifies Agent audit snapshot ===
Offline verifier result: verified=True tenant=acme

DEMO_PASSED: Sig v2 + SSE + BP03R1 circuit breaker + BP03R2 erasure + offline audit verified.
```

---

## 3. Runnable Example 2: Dynamic Model Provider Routing & Tenant Lifecycle

Demonstrates Control Plane tenant registration, blocking forbidden internal env-var references (`400`), registering a global OpenAI-compatible provider + live `/models` health probe, overriding routing for a single tenant with a keyless local provider, suspending the tenant (`423`), and verifying the hash-chained Platform Audit Ledger:

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/provider_routing_and_rbac_demo.py
```

Source: [examples/provider_routing_and_rbac_demo.py](../examples/provider_routing_and_rbac_demo.py)

Expected output:

```text
=== 1. Register tenant `acme` in Platform Control Plane ===
HTTP 201: state=active version=1

=== 2. Reject internal secret exfiltration & register global provider (env-var ref only) ===
Forbidden env var rejected -> HTTP 400: control-plane-forbidden-api-key-env-var
Global provider health probe -> HTTP 200: reachable=True models=2

=== 3. Execute tenant turn routed to global provider, then override with keyless tenant provider ===
Turn 1 routed to provider=deepseek-global: Served via authenticated-global provider.
Turn 2 routed to provider=acme-ollama-override: Served via keyless-local-override provider.

=== 4. Suspend tenant (HTTP 423) & inspect hash-chained Platform Audit Ledger ===
Suspended tenant turn blocked -> HTTP 423: tenant-suspended:acme
Platform audit ledger -> HTTP 200: items=4 latest_action=tenant.transition.suspended hash_chain_linked=True

DEMO_PASSED: Provider routing, tenant override, suspension (423), and audit chain verified.
```

---

## 4. Runnable Example 3: Office Studio Theming, On-Demand `office` Capability & Governed Sharing

Verifies the on-demand composable `office` sandbox capability plugin (`deploy/sandbox/plugins/office/`), fail-closed preview defaults vs the Office Studio product preset, doc-type-aware Collabora Online WOPI session launches (`v_doctype=spreadsheet|presentation|text` with `UITheme` and readonly/edit fencing), and governed read-only share snapshot isolation:

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/office_and_preview_studio_demo.py
```

Source: [examples/office_and_preview_studio_demo.py](../examples/office_and_preview_studio_demo.py)

---

## 5. Runnable Example 4: Zero-Dependency OTLP Tracing & Langfuse v4 Governance

Demonstrates Veronica's zero-dependency internal tracing pipeline (`CAP-13`) with no containers or external services required by default: verifies fail-closed default authorization (`DenyAllExportAuthorizer`) for external Langfuse Cloud endpoints, exports a multi-span Langfuse v4 OTLP/HTTP JSON trace tree (`x-langfuse-ingestion-version: 4`, Basic Auth, token usage, catalog-allowlisted model) to an in-process loopback collector in `prod_zero_pii`, and verifies `dev_whitebox` URL credential/query stripping plus `reasoning_content` blocking directly on exported wire JSON bytes:

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_otlp_langfuse_demo.py
```

Source: [examples/governed_otlp_langfuse_demo.py](../examples/governed_otlp_langfuse_demo.py)

Expected terminal output:

```text
=== 1. Fail-Closed Default Governance (External Langfuse Cloud Without BP03R2 Authorizer) ===
  Verified fail-closed external runtime export: enabled=1 authorizer_configured=0 auth_denied_total=1 exported=0

=== 2. Offline Loopback Langfuse v4 Trace Tree (`prod_zero_pii`) ===
  Exported trace_id=... spans=9 header(x-langfuse-ingestion-version)=4 model=veronica-stub-v1 wire=gemini_generate usage_details={"input":62,"input_cache_read":80,"output":58,"total":200} exported_total=9

=== 3. `dev_whitebox` URL Credential Stripping & Reasoning Isolation ===
  Exported redacted dev_whitebox trace_id=... verified URL credentials stripped ([REDACTED_QUERY]) and zero secret/reasoning leaks.

DEMO_PASSED: Governed OTLP/Langfuse v4 trace tree, redaction boundaries, and fail-closed authorization verified.
```

To also verify live synthetic ingestion and `/api/public/v2/observations` readback against a running local or private-VPC Langfuse v4 instance, pass `--live` with `VERONICA_DEMO_LANGFUSE_URL`, `VERONICA_DEMO_LANGFUSE_PUBLIC_KEY`, and `VERONICA_DEMO_LANGFUSE_SECRET_KEY` (see [OTLP Trace & Langfuse Integration Guide](OBSERVABILITY_OTLP_LANGFUSE.md)).

---

## 6. Customizing Web Studio in the Upgrade-Safe Extension Zone (`apps/web/extensions/`)

Do **not** edit `apps/web/studio.config.ts` or `apps/web/studio.policy.ts` directly. Teams can white-label the Web Studio, register custom plugins or `/ext/<slug>` pages, and add server-enforced HITL-gated tools exclusively inside the downstream extension zone (`apps/web/extensions/index.ts` and `apps/web/extensions/policy.ts`) without touching BFF authentication, Sig v2 signing, or upstream core files:

```ts
// apps/web/extensions/index.ts
import { defineStudioExtension } from '../plugins/registry';

export const studioExtension = defineStudioExtension({
  branding: {
    productName: 'Acme AI Workbench',
    tagline: 'Governed Enterprise Agent Platform',
    logoText: 'A',
    accentColor: '#0ea5e9',
    accentMuted: 'rgba(14, 165, 233, 0.14)',
  },
  // Selectively disable individual built-in starter skills without editing studio.config.ts
  disabledStarterSkillIds: ['skill.template.deck'],
  plugins: [/* your custom StudioPlugin instances */],
  pages: [/* optional /ext/<slug> ExtensionPageDefinition entries */],
});
```

```ts
// apps/web/extensions/policy.ts (strictly free of React/JSX/DOM imports)
// Additive over upstream DEFAULT_HITL_APPROVAL_TOOLS in apps/web/studio.policy.ts;
// enforced in both the BFF route handlers and Workspace UI.
export const EXTENSION_HITL_APPROVAL_TOOLS: readonly string[] = [
  'custom_write_module',
];
```

Official optional first-party packs (`wechat-article`, `xiaohongshu-note`) remain default-off upstream and are enabled at build time via `VITE_VERONICA_PLUGIN_PACKS` (legacy `NEXT_PUBLIC_VERONICA_PLUGIN_PACKS` fallback; see [apps/web/plugins/packs/README.md](../apps/web/plugins/packs/README.md)). Teams building a completely bespoke SPA on the Veronica BFF contract can copy [apps/web/templates/minimal-app/](../apps/web/templates/minimal-app/README.md). For the full customization architecture, multi-SPA separation, BFF/SSE wire contract, and upstream upgrade workflow, see [Web Developer Guide](WEB_DEVELOPER_GUIDE.md) and [Business Secondary Development & Upgrade Specification](BUSINESS_DEVELOPMENT_GUIDE.md).

To enable Enterprise OIDC SSO (Okta, Entra ID, Keycloak, Google Workspace), set environment variables on the Web Studio server—no code changes required:

```bash
export STUDIO_AUTH_MODE=oidc
export OIDC_ISSUER_URL=https://idp.example.com
export OIDC_CLIENT_ID=veronica-studio
export OIDC_CLIENT_SECRET='<oidc-client-secret>'
export OIDC_REDIRECT_URI=https://studio.example.com/api/auth/oidc/callback
```

---

## 7. Offline Dual-Language Audit Verification (Python + Go)

Export any tenant audit snapshot (via `/ui`, `/admin`, or `GET /v1/tenants/{tenant}/agent/audit`) and verify it completely offline with both independent implementations:

```bash
# Python 3.14+ verifier (zero external deps)
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli \
  verify-agent-audit-snapshot --file agent_audit.json

# Independent Go 1.26+ Witness verifier (zero external deps)
(cd tools/witness_go && go run . verify-agent-audit /path/to/agent_audit.json)
```

Both tools return `"verified": true` on intact snapshots and fail closed with a non-zero exit code if even a single byte, count, or maturity flag is tampered with.
