<p align="center">
  <img src="docs/assets/logo.png" alt="Veronica — Governed AI Agent Execution Platform" width="116" />
</p>

<h1 align="center">Veronica</h1>

<p align="center">
  <strong>Governed AI Agent Execution Platform — multi-tenant isolation, hard token-budget circuit breaking, and cross-language tamper-evident audit.</strong><br/>
  Zero-dependency Python 3.14+ core runtime · Independent zero-dependency Go Witness · Non-root read-only containers &amp; PostgreSQL 18 HA
</p>

<p align="center">
  <a href="https://github.com/shell-echo/veronica/actions/workflows/veronica-ci.yml"><img src="https://github.com/shell-echo/veronica/actions/workflows/veronica-ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.14%2B-3776AB?logo=python&logoColor=white" alt="Python 3.14+" />
  <img src="https://img.shields.io/badge/Go-1.26%2B-00ADD8?logo=go&logoColor=white" alt="Go 1.26+" />
  <img src="https://img.shields.io/badge/Runtime-Docker%20%7C%20Kubernetes%20%7C%20PostgreSQL%2018-2496ED" alt="Runtime" />
  <img src="https://img.shields.io/badge/MCP-HTTP%20%26%20stdio-7C3AED" alt="MCP Native" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT" /></a>
</p>

<p align="center">
  <a href="README.zh-CN.md">简体中文</a> &nbsp;·&nbsp;
  <a href="docs/EXAMPLES.md">Examples</a> &nbsp;·&nbsp;
  <a href="docs/QUICKSTART.md">Quickstart</a> &nbsp;·&nbsp;
  <a href="docs/ARCHITECTURE.md">Architecture</a> &nbsp;·&nbsp;
  <a href="docs/DEPLOYMENT.md">Deployment</a> &nbsp;·&nbsp;
  <a href="docs/VERIFICATION.md">Verification</a> &nbsp;·&nbsp;
  <a href="STATUS.md">Status</a> &nbsp;·&nbsp;
  <a href="SECURITY.md">Security</a> &nbsp;·&nbsp;
  <a href="docs/README.md">Docs</a>
</p>

---

## Why Veronica?

`veronica` is an enterprise AI Agent runtime built around **strict multi-tenant isolation**, **default-deny ("fail-closed") safety**, and **independent offline verification** across Python 3.14+ and Go 1.26+.

| Pillar | What It Gives You |
| :--- | :--- |
| **Three-Tier Isolation** | Separates **End Users (`principal`) → Tenants (`tenant_id`) → Platform Core (`/v1/platform/*`)** with tenant/platform RBAC, dynamic model routing, tenant suspend/archive controls, and signed server-to-server requests (HMAC-SHA256 or rotatable Ed25519). |
| **Governed Agent & Open Protocols** | Enforces model allowlists, pre-call token-budget reservations, hard circuit breakers, crash recovery, branching sessions with verifiable erasure, OpenAI Chat/Responses gateways, and MCP tool hosting (`HTTP` & `stdio`). |
| **Four-SPA Customizable Web Suite** | Ships a decoupled **Node.js 26 + Vite 8** frontend (`apps/web/`) with four isolated SPAs (`Studio`, `Tenant Console`, `Platform Control Plane`, `Public Surfaces`), a zero-dep standalone Node 26 BFF, built-in **Developer Docs**, and an upgrade-safe `extensions/` customization zone. |
| **Dual-Language Offline Audit** | Core Python and an independent zero-dependency Go Witness verify exported audit snapshots and governance bundles completely offline with identical canonical JSON rules. |

> Unfamiliar with terms like **fail-closed**, **CAS**, **HITL**, **SoD**, or **BFF**? See the plain-language glossary in [docs/TERMINOLOGY.md](docs/TERMINOLOGY.md).

---

## Live Preview (Four-SPA Web Studio, Tenant Console, Control Plane & Developer Docs)

<table>
  <tr>
    <td width="50%">
      <strong>User Workspace (<code>/chat</code>)</strong><br/>
      <img src="docs/assets/studio-workspace.png" alt="Veronica User Workspace" />
    </td>
    <td width="50%">
      <strong>Tenant Console (<code>/tenant</code>)</strong><br/>
      <img src="docs/assets/studio-tenant-console.png" alt="Veronica Tenant Console" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>Platform Control Plane (<code>/admin</code>)</strong><br/>
      <img src="docs/assets/studio-control-plane.png" alt="Veronica Platform Control Plane" />
    </td>
    <td width="50%">
      <strong>Built-In Developer Docs (<code>/tenant/api-docs</code>)</strong><br/>
      <img src="docs/assets/studio-developer-docs.png" alt="Veronica Built-In Developer Docs" />
    </td>
  </tr>
</table>

See [Live Demos & Runnable Examples](docs/EXAMPLES.md) and [examples/](examples/README.md) for zero-dependency runnable Python demos, `export-openapi` CLI usage, and `apps/web/extensions/` customization recipes.

---

## Architecture Overview

![Veronica System Architecture](docs/assets/architecture.svg)

See [Architecture](docs/ARCHITECTURE.md) for the full layer model, execution & crash-recovery flows, RBAC matrices, and storage guarantees.

---

## Key Capabilities

### Zero-Dependency Core
- Both the core Python runtime (`pyproject.toml`: `dependencies = []`) and the offline Go Witness (`tools/witness_go/go.mod`) run on pure standard libraries.
- Optional production adapters (`uvicorn`, `cryptography`, `httpx`, `asyncpg`) stay strictly isolated behind adapter boundaries.

### Governed Agent Runtime
- **Budget & Concurrency Safety**: Reserves token budgets before each model call, enforces hard post-call circuit breakers, prevents stale-worker double-charging via concurrency leases, and reconciles mid-flight crashes automatically.
- **Branching Sessions & Verifiable Erasure**: Supports tree-structured conversation branches (`POST .../branch`), cooperative run cancellation (`POST .../cancel`), strict isolation of model reasoning traces (`reasoning_content`), and full-tree erasure with tamper-evident tombstones.
- **OpenAI, Streaming & MCP Native**: Exposes tenant-scoped OpenAI Chat Completions (sync & SSE), OpenAI Responses API (sync, SSE & ASGI WebSocket), `/v1/tenants/{tenant}/agent/ws`, and MCP JSON-RPC over HTTP and `stdio` (`2025-11-25` through `2024-11-05`).

### Enterprise Control Plane & Customizable Web Suite (`apps/web/`)
- **Control Plane (`/v1/platform/*`)**: Tenant lifecycle (`active` / `suspended` `423` / `archived` `410`), dynamic RBAC with version checks and anti-lockout, multi-provider model registry & dynamic routing (env-var-only secrets), budget freeze/recovery, and hash-chained audit logs.
- **Four-SPA Frontend + Standalone BFF**: Isolated `spa/studio`, `spa/tenant-console`, `spa/control-plane`, and `spa/public-surfaces` behind a zero-external-dep Node 26 BFF with OIDC PKCE/JWKS login, live RBAC session eviction, 4-tier catalog i18n, zero-flash plane switching, and built-in zero-CDN **Developer Docs** (`/tenant/api-docs`, `/admin/api-docs`).

### Observability & Production HA
- **Optional OTLP & Langfuse v4 Tracing (`partial`)**: Pure-stdlib trace pipeline (`src/veronica/telemetry/`) with zero-PII production defaults, redacted local debugging, fail-closed external export authorization, and Compose overlays for local or external Langfuse ([OTLP & Langfuse Guide](docs/OBSERVABILITY_OTLP_LANGFUSE.md)).
- **High-Availability Operations**: Non-root read-only containers (`Dockerfile` `--target a3`, `compose.yaml`), PostgreSQL 18 shared state with WAL-logged anti-replay nonces, canonical `X-Veronica-Sig-Version: 2` signing, bounded stream backpressure (`429`), graceful shutdown draining, Kubernetes manifests (`deploy/k8s/`), zero-downtime Ed25519 rotation, and zero-PII Prometheus metrics.

> **Supported Scope & Honesty Boundary**
> - **Modules**: Built-in modules are audited trusted code (isolated in a stripped-environment subprocess by default; untrusted third-party code still requires an external container or microVM).
> - **WebSocket Transport**: `MultiTenantAsgiAdapter` implements pure-stdlib ASGI WebSocket, while the locked optional wheel manifests omit `websockets`/`wsproto`; live network WebSocket transport requires supplying a WebSocket-capable ASGI server. Pure-stdlib HTTP serves HTTP and SSE only.
> - **Governance Markers**: Built-in engineering verifiers produce objective candidate evidence while keeping formal governance flags honest (`prototype_only=true`, `production_approved=false`; see [plans/README.md](plans/README.md)).

---

## Quickstart

### 1. Local Zero-Dependency Web Workbench (`/ui`)

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo
```

Open the printed `/ui` URL to test governed WorkOrders, module admission/revocation, Agent budget grants, audit snapshot exports, and session erasure.

### 2. Full Four-SPA Web Studio & Consoles (`apps/web/`)

```bash
cd apps/web && pnpm install && pnpm bootstrap
```

This single command starts a local Veronica runtime (demo RBAC + `acme` tenant + 4 built-in modules) and opens `http://127.0.0.1:3000`:

- **User Workspace (`/chat`, `/workspace`)**: Live SSE chat, Markdown/code highlighting, sandboxed Artifacts preview, branch tree graph, and HITL tool approval prompts.
- **Tenant Console (`/tenant`)**: Self-service tenant administration (grants, modules, capabilities, sandboxes, preview policies, snapshots) and tenant-scoped **Developer Docs** (`/tenant/api-docs`).
- **Platform Control Plane (`/admin`)**: Cross-tenant lifecycle, providers/routing, dynamic RBAC, platform audit logs, and full-scope **Developer Docs** (`/admin/api-docs`).
- **Public Surfaces (`/share/:token`, `/p/:token`)**: Read-only share viewer and isolated mobile media handoff.

**Want to customize for your team?** Put branding, plugins, custom `/ext/<slug>` pages, and extra HITL rules inside `apps/web/extensions/` — or copy [apps/web/templates/minimal-app/](apps/web/templates/minimal-app/README.md). See [Web Developer Guide](docs/WEB_DEVELOPER_GUIDE.md), [Extension SDK Guide](docs/EXTENSION_SDK_GUIDE.md), and [apps/web/README.md](apps/web/README.md).

### 3. Production-Like Container Stack (ASGI + Ed25519 + PostgreSQL 18)

```bash
VERONICA_POSTGRES_PASSWORD='<strong-password>' \
VERONICA_ED25519_PUBKEYS_FILE=/path/to/ed25519_pubkeys.json \
docker compose up --build
```

Add the Web Studio overlay without editing `compose.yaml`:

```bash
docker compose -f compose.yaml -f deploy/compose/studio.yaml up --build
```

Key endpoints once running: `GET /health`, `GET /ready`, `GET /openapi.json`, `GET /ui`, and `GET /metrics?format=prometheus`. See [Quickstart](docs/QUICKSTART.md) and [Deployment & Operations](docs/DEPLOYMENT.md) for details.

---

## Primary CLI Subcommands

| Command | Purpose |
| :--- | :--- |
| `demo-workbench` | Launch the local zero-dependency Web Workbench (`/ui`) |
| `serve-multitenant` | Run the pure-stdlib multi-tenant HTTP server (optional `--require-hmac`) |
| `serve-asgi` | Run the optional Uvicorn ASGI server (SQLite or PostgreSQL, Ed25519 or HMAC) |
| `serve-mcp` | Run the tenant-bound MCP `stdio` JSON-RPC tool host |
| `export-openapi` | Export deterministic OpenAPI 3.1.0 JSON (`--out`, `--compact`) with zero external deps |
| `verify-audit-snapshot` | Offline tamper-evident verification of WorkOrder audit snapshots |
| `verify-module-audit-snapshot` | Offline verification of governed module audit snapshots |
| `verify-agent-audit-snapshot` | Offline verification of Agent session & erasure audit snapshots |
| `verify-production-readiness` | 8-check readiness verification (supports `--verify-archived-crypto`) |
| `verify-signed-gate-bundle` | Ed25519 keyring signature & separation-of-duties verification |
| `verify-k8s-contracts` | Static security contract checks across Kubernetes manifests |

See [Verification & Audit Guide](docs/VERIFICATION.md) and [Go Witness Manual](tools/witness_go/README.md) for the complete Python and 13-subcommand Go Witness matrix.

---

## Repository Layout

| Path | Responsibility |
| :--- | :--- |
| `src/veronica/` | Core Python runtime, CLI, Control Plane, HTTP/ASGI/WebSocket adapters, auth, Agent gateway, MCP host, and offline verifiers |
| `apps/web/` | Decoupled Node 26 + Vite 8 Four-SPA Web Suite (`studio`, `tenant-console`, `control-plane`, `public-surfaces`), standalone BFF, Developer Docs, SDK, and `templates/minimal-app/` |
| `examples/` | Self-contained, zero-dependency runnable Python demos (OpenAI SSE & budgets, provider routing & RBAC, Office/preview isolation, OTLP/Langfuse tracing) |
| `modules/` | Built-in audited governed modules (`echo`, `audit_summary`, `workspace_search`, `json_policy_eval`) |
| `extensions/` | Built-in declarative skills (`extensions/skills/`) and downstream extension zones (`VERONICA_EXTRA_MODULES_DIR`, `VERONICA_EXTRA_SKILLS_DIR`; see [extensions/README.md](extensions/README.md)) |
| `deploy/` | Docker Compose profiles (`deploy/compose/`), Collabora Office theme (`deploy/office/`), on-demand `office` sandbox plugin (`deploy/sandbox/plugins/office/`), and Kubernetes baselines (`deploy/k8s/`) |
| `tools/witness_go/` | Zero-dependency Go offline verifier (13 independent subcommands) |
| `tools/runtime/` | SHA-256 locked optional ASGI/Ed25519/PostgreSQL wheel manifests and pure-stdlib installers |
| `tools/contract/` | Locked contract artifact hydration helper (`--download-artifacts-only`) |
| `spec/` | Unidirectional domain blueprints (`spec/blueprint/`) and executable contracts (`spec/contract/`) |
| `tests/` | Unit, contract, integration, PostgreSQL concurrency, and Python/Go parity suites |
| `docs/` | Bilingual guides, architecture diagrams, SDK references, and runbooks ([docs/README.md](docs/README.md)) |
| `plans/` | Formal governance sign-off archive and traceability index |

---

## Validation

On a fresh clone, restore the 9 SHA-256 locked contract artifacts first (`tools/contract/artifacts/` is gitignored):

```bash
# 1. Restore locked contract artifacts (required on a clean checkout)
python3 -B tools/contract/setup.py --download-artifacts-only

# 2. Core Python unit & integration suites (zero mandatory external deps)
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.unit.test_telemetry_otlp tests.unit.test_skills
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"

# 3. Zero-dependency Go Witness verification
(cd tools/witness_go && go vet ./... && go test -count=1 ./...)

# 4. Kubernetes static contract check
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-k8s-contracts

# 5. Four-SPA Web Studio tests, typecheck & build (Node 26 + pnpm 12)
(cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
```

> To build the optional `tools/runtime/.venv` (ASGI + Ed25519 + PostgreSQL 18 on **Linux `x86_64`/`arm64`, CPython 3.14**), see [tools/runtime/README.md](tools/runtime/README.md) and [docs/VERIFICATION.md](docs/VERIFICATION.md).

---

## Architecture Discipline, Security & License

- **Architecture Order**: Veronica enforces `Blueprint -> Contract -> Application -> Module`. Downstream layers consume locked upstream contracts without weakening gates or formal approval markers (see [plans/README.md](plans/README.md) and [References](docs/REFERENCES.md)).
- **Security Policy**: Supported trust boundaries, private vulnerability reporting, and production hardening checklists live in [SECURITY.md](SECURITY.md) ([简体中文](SECURITY.zh-CN.md)).
- **License**: Released under the [MIT License](LICENSE).
