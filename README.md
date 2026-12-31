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

`veronica` is a governed enterprise AI Agent runtime designed around strict authority boundaries, fail-closed execution invariants, and independent dual-language verification across **Python 3.14+** and **Go 1.26+**:

- **Three-Tier Multi-Tenant Isolation & Enterprise Control Plane (`User -- Tenant (Business Layer) -- Platform Core Layer`)**: Strictly separates End Users (`principal`), Tenant Business Workspaces (`tenant_id`), and the Platform Core Control Plane. Isolates every WorkOrder, Module grant, Agent turn, and session by tenant and principal, backed by explicit Tenant RBAC (`tenant_admin`, `agent_operator`, `workorder_operator`, `module_operator`, `auditor`), fail-closed Platform Core APIs (`/v1/platform/*` for tenant lifecycle `active`/`suspended`/`archived`, dynamic RBAC with version CAS & anti-lockout, tenant-aware **Model Provider Registry & Routing** with env-var-only key references and live `/models` health probes, budget freeze & recovery, and hash-chained audit logging), and request-level HMAC-SHA256 / 3-phase rotatable Ed25519 signatures.
- **Governed Agent & Open-Protocol Surface**: Provides model allowlists, atomic pre-call budget reservations + lease/epoch fencing, post-call hard circuit breakers with overage visibility, crash reconciliation across independent stores, branching tree sessions with cryptographic full-tree erasure tombstones, OpenAI Chat Completions (sync + SSE) & Responses API (`/openai/v1/responses`), pure-stdlib ASGI WebSocket (`scope['type'] == 'websocket'`), multi-revision MCP host (`HTTP` & `stdio`), an embedded zero-CDN diagnostic workbench (`GET /ui`), and a customizable **Node.js 26 Active LTS + Vite 8 Four-SPA + Standalone Node 26 BFF** Web Studio & Control Plane suite (`apps/web/`: isolated `spa/studio`, `spa/tenant-console`, `spa/control-plane`, `spa/public-surfaces`, built-in zero-CDN **Developer Docs** at `/tenant/api-docs` & `/admin/api-docs`, deterministic CLI OpenAPI 3.1.0 export, plus copyable `templates/minimal-app/`) with OIDC PKCE + pure-Node JWKS verification, live RBAC session eviction, 4-tier catalog i18n, monochrome UI consistency, zero-flash cross-SPA switching, Markdown/Artifacts/Branch Tree Graph, and server-side HITL tool approval gating.
- **Dual-Language Offline Audit**: Core Python and independent Go Witness binaries share strict canonical JSON rules and verify audit snapshots, lock baselines, kernel freeze chains, and signed gate bundles completely offline.

---

## Live Preview (Four-SPA Web Studio, Tenant Console, Control Plane & Developer Docs)

<table>
  <tr>
    <td width="50%">
      <strong>User Workspace (<code>/chat</code>)</strong><br/>
      <img src="docs/assets/studio-workspace.png" alt="Veronica User Workspace" />
    </td>
    <td width="50%">
      <strong>Tenant Console (<code>/tenant/preview</code>)</strong><br/>
      <img src="docs/assets/studio-tenant-console.png" alt="Veronica Tenant Console" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>Platform Control Plane (<code>/admin/capabilities</code>)</strong><br/>
      <img src="docs/assets/studio-control-plane.png" alt="Veronica Platform Control Plane" />
    </td>
    <td width="50%">
      <strong>Built-In Developer Docs (<code>/tenant/api-docs</code>)</strong><br/>
      <img src="docs/assets/studio-developer-docs.png" alt="Veronica Built-In Developer Docs" />
    </td>
  </tr>
</table>

See [Live Demos & Runnable Examples](docs/EXAMPLES.md) and [examples/](examples/README.md) for zero-dependency runnable Python scripts (`governed_openai_sse_demo.py`, `provider_routing_and_rbac_demo.py`, `office_and_preview_studio_demo.py`, `governed_otlp_langfuse_demo.py`), expected terminal output, `export-openapi` CLI usage, and `apps/web/extensions/` customization recipes.

---

## Architecture Overview

![Veronica System Architecture](docs/assets/architecture.svg)

See [Architecture](docs/ARCHITECTURE.md) for the full layer model, execution & reconciliation flows, RBAC permission matrix, and persistence boundaries.

---

## Key Capabilities

- **Zero Mandatory Core Dependencies**: Both the core Python runtime (`pyproject.toml`: `dependencies = []`) and the offline Go Witness (`tools/witness_go/go.mod`) run on pure standard libraries; `uvicorn`, `cryptography`, `httpx`, and `asyncpg` are strictly isolated behind optional adapter boundaries.
- **Governed Agent Runtime**:
  - Pre-call atomic budget reservations across messages, `reasoning_content`, tool definitions, tool call IDs, and `max_tokens`, plus pluggable `prompt_token_estimator`, monotonic SQL/PG `turn_id`, and lease/epoch fencing.
  - Hard post-call circuit breaking, split-commit crash reconciliation (usage ledger vs pending turn receipt), atomic tool-call deduplication (`AgentToolCallClaimPort`), and cooperative run cancellation (`POST .../agent/runs/{run_id}/cancel`).
  - Branching tree sessions (`agent_session_entries`, `version` CAS, `active_leaf_id`, `POST .../branch`) with proof-versioned v2 full-tree cryptographic erasure tombstones (`sqlite-secure-delete-and-wal-checkpoint` with `erasure_proof_version` and pending recovery on blocked WAL checkpoints; `postgresql-logical-delete-tombstone` on PostgreSQL) and strict tri-split isolation of `reasoning_content`.
- **OpenAI, Streaming & MCP Compatibility**: Governed OpenAI Chat Completions (`/v1/tenants/{tenant}/openai/v1/chat/completions`, sync & SSE), OpenAI Responses API (`/v1/tenants/{tenant}/openai/v1/responses`, sync, SSE, and ASGI WebSocket), `/v1/tenants/{tenant}/agent/ws` ASGI WebSocket, plus MCP JSON-RPC over HTTP and `stdio` supporting protocol revisions `2025-11-25` through `2024-11-05`.
- **Zero-Dependency OTLP Tracing & Optional Langfuse v4 Integration (Observability Foundation, `partial`)**: Pure-stdlib internal trace pipeline (`src/veronica/telemetry/`) with per-stream isolated ContextVars, closed-domain `prod_zero_pii` / redacted `dev_whitebox` profiles, fail-closed export authorization, explicit `standard` / `langfuse_v3` / `langfuse_v4` OTLP/HTTP JSON projectors, optional local Compose overlay (`deploy/compose/observability.langfuse.yaml`), and backend-free external OTLP/Langfuse Cloud overlay (`deploy/compose/observability.otlp.yaml`) — see [OTLP Telemetry & Langfuse Integration](docs/OBSERVABILITY_OTLP_LANGFUSE.md).
- **Production Operations & HA**: PostgreSQL + Ed25519 production-like non-root read-only containers (`Dockerfile` target `a3`, `compose.yaml`), PostgreSQL 18 shared CAS state with `pg_advisory_lock` fencing and WAL-logged replay nonces (verified eagerly at signed startup and `/ready`), `X-Veronica-Sig-Version: 2` canonical request signing for streaming/tree/cancel/WS routes, bounded stream backpressure (`429`) with `RUNNING -> DRAINING -> CLOSED` shutdown draining, Kubernetes manifests (`deploy/k8s/`), zero-downtime 3-phase Ed25519 key rotation, and zero-PII Prometheus metrics (`GET /metrics?format=prometheus`).

> **Supported Scope & Honesty Boundary**<br/>
> Built-in governed modules run as audited trusted code (`subprocess` isolation by default for stripped env, timeout, output caps, and process-group reaping, or `VERONICA_MODULE_EXECUTION_ISOLATION=in_process` for explicit in-process execution). Hostile untrusted third-party modules still require an external container or microVM boundary. `MultiTenantAsgiAdapter` implements pure-stdlib ASGI WebSocket (`scope['type'] == 'websocket'`), while the locked optional ASGI/PostgreSQL `requirements.*.lock.json` wheel sets omit `websockets`/`wsproto`, so live network WebSocket transport requires providing an external WebSocket-capable ASGI server; stdlib HTTP serves HTTP and SSE only. Engineering verifiers emit objective candidate evidence while keeping formal governance flags (`prototype_only=true`, `production_approved=false`) honest under [plans/README.md](plans/README.md).

---

## Quickstart

### 1. Local Zero-Dependency Web Workbench

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo
```

Open the printed `/ui` URL in your browser to run governed WorkOrders, admit/invoke/revoke modules, issue Agent budget grants, execute multi-turn sessions, export tamper-evident audit snapshots, and test session erasure.

### 2. Customizable Web Studio & Enterprise Control Plane Template (`apps/web/`)

```bash
cd apps/web && pnpm install && pnpm bootstrap
```

Starts a local Veronica runtime with an ephemeral HMAC secret, demo Platform/Tenant/User RBAC policies, seeded `acme` tenant, admitted governed extension modules, and the **Node.js 26 Active LTS + Vite 8 Four-SPA + Standalone Node 26 BFF** Web Studio (`http://127.0.0.1:3000`) reflecting the three-tier **User -> Tenant -> Platform** model across four isolated SPAs: `/chat` & `/workspace` (`spa/studio`, end-user live SSE chat with Markdown/syntax highlighting, CSP-sandboxed HTML/SVG Artifacts panel, visual branching tree graph, server-enforced HITL tool approval gate, role-gated Developer Docs shortcut, and plugin tool renderers), `/tenant` (`spa/tenant-console`, dedicated customer-facing Tenant Administration & tenant-scoped Developer Docs decoupled via pure-JSON `ui-capabilities.manifest.json`, zero platform ops code), `/admin` (`spa/control-plane`, pure cross-tenant Platform Operations & full-scope Developer Docs), and `/share/:token` & `/p/:token` (`spa/public-surfaces`). Downstream teams should customize branding, business plugins, custom `/ext/<slug>` pages, copy overrides, and additive HITL policies inside the upgrade-safe `apps/web/extensions/` zone (or copy [apps/web/templates/minimal-app/](apps/web/templates/minimal-app/README.md)) and load custom governed extension modules or declarative skills via `VERONICA_EXTRA_MODULES_DIR` / `VERONICA_EXTRA_SKILLS_DIR` (see [Web Developer Guide](docs/WEB_DEVELOPER_GUIDE.md), [Platform Extension Foundation](docs/PLATFORM_EXTENSION_FOUNDATION.md), [Extension SDK Guide](docs/EXTENSION_SDK_GUIDE.md), [Business Development & Upgrade Guide](docs/BUSINESS_DEVELOPMENT_GUIDE.md), [Plugins & Security Sandbox Guide](docs/PLUGIN_AND_SANDBOX_GUIDE.md), and [apps/web/README.md](apps/web/README.md)), or overlay on Docker Compose via `docker compose -f compose.yaml -f deploy/compose/studio.yaml up --build`.

### 3. Multi-Tenant Container Stack (ASGI + Ed25519 + PostgreSQL 18)

```bash
VERONICA_POSTGRES_PASSWORD='<strong-password>' \
VERONICA_ED25519_PUBKEYS_FILE=/path/to/ed25519_pubkeys.json \
docker compose up --build
```

Key operational endpoints once started:

- Health & readiness probes: `GET /health`, `GET /ready`
- Machine-readable API schema: `GET /openapi.json`
- Embedded zero-CDN workbench: `GET /ui`
- Zero-PII Prometheus metrics: `GET /metrics?format=prometheus` (signature-authenticated)

For stdlib HTTP, ASGI, OpenAI SDK base URL wiring, MCP `stdio`, and Kubernetes instructions, see [Quickstart](docs/QUICKSTART.md) and [Deployment & Operations](docs/DEPLOYMENT.md).

---

## Primary CLI Subcommands

| Command | Purpose |
| :--- | :--- |
| `demo-workbench` | Launch the local zero-dependency Web Workbench (`/ui`) |
| `serve-multitenant` | Run the pure-stdlib multi-tenant HTTP server (optional `--require-hmac`) |
| `serve-asgi` | Run the optional Uvicorn ASGI server (SQLite or PostgreSQL) with Ed25519 or HMAC auth |
| `serve-mcp` | Run the tenant-bound MCP `stdio` JSON-RPC tool host |
| `export-openapi` | Deterministically export the OpenAPI 3.1.0 JSON specification (`--out`, `--compact`) with zero external dependencies |
| `verify-audit-snapshot` | Offline tamper-evident verification of WorkOrder audit snapshots |
| `verify-module-audit-snapshot` | Offline verification of governed module audit snapshots |
| `verify-agent-audit-snapshot` | Offline verification of Agent session & erasure audit snapshots |
| `verify-production-readiness` | 8-check readiness verification (supports `--verify-archived-crypto`) |
| `verify-signed-gate-bundle` | Ed25519 keyring signature & separation-of-duties verification |
| `verify-k8s-contracts` | Static security contract checks across Kubernetes manifests |

See [Verification & Audit Guide](docs/VERIFICATION.md) and [Go Witness Manual](tools/witness_go/README.md) for the complete Python CLI and 13-subcommand Go Witness matrix.

---

## Repository Layout

| Path | Responsibility |
| :--- | :--- |
| `src/veronica/` | Platform runtime, CLI, Enterprise Control Plane, multi-tenant HTTP/ASGI adapters, Ed25519/HMAC auth, Agent gateway, MCP host, offline verifiers |
| `apps/web/` | Decoupled, developer-customizable four-SPA Web Studio, Tenant Console & Platform Control Plane suite (Node.js 26 Active LTS, Vite 8, React 19, React Router 8, TypeScript 7, **shadcn/ui** + Radix UI monochrome Light/Dark theme, zero-dep standalone Node 26 BFF, OIDC PKCE + pure-Node JWKS, isolated `spa/studio`, `spa/tenant-console`, `spa/control-plane`, `spa/public-surfaces`, built-in zero-CDN Developer Docs, 4-tier catalog i18n, `sdk/index.ts`, `templates/minimal-app/`, plugin & HITL policy) |
| `examples/` | Self-contained zero-dependency runnable demos (Sig v2 + OpenAI SSE + budget circuit breaker + erasure, dynamic Model Provider routing + tenant lifecycle + audit chain, Office Studio theming + on-demand `office` sandbox plugin + governed share isolation, and OTLP/Langfuse v4 trace tree + redaction & fail-closed authorization) |
| `modules/` | Built-in audited governed modules (`echo`, `audit_summary`, `workspace_search`, `json_policy_eval`) |
| `extensions/` | Built-in declarative skills (`extensions/skills/`) and upgrade-safe downstream extension zones (`extensions/modules/` via `VERONICA_EXTRA_MODULES_DIR`, plus external governed skill catalogs via `VERONICA_EXTRA_SKILLS_DIR`; see [extensions/README.md](extensions/README.md)) |
| `deploy/` | Deployment manifests: root `compose.yaml` (PostgreSQL + Ed25519 production-like stack default), specialized Compose files (`deploy/compose/`), native Collabora Office Studio theme package (`deploy/office/`), on-demand sandbox capability plugins (`deploy/sandbox/plugins/office/`), and hardened Kubernetes baselines (`deploy/k8s/`) |
| `tools/witness_go/` | Zero-dependency Go offline verifier (13 independent subcommands) |
| `tools/runtime/` | Locked optional ASGI/Ed25519/PostgreSQL container wheel manifests and SHA-256 verified installer |
| `tools/contract/` | Locked contract source inputs hydration helper (`--download-artifacts-only` for clean checkouts) |
| `spec/` | Unidirectional domain blueprints (`spec/blueprint/`) and executable contracts (`spec/contract/`) |
| `tests/` | Contract conformance and integration test suites across SQLite, PostgreSQL, ASGI, and Go parity |
| `docs/` | Architecture diagrams, quickstart, deployment, verification, terminology, roadmap, and references |
| `plans/` | Formal governance sign-off archive and traceability index |

---

## Validation

On a fresh clone, hydrate the 9 locked contract artifacts first (`tools/contract/artifacts/` is gitignored) so `verify-production-readiness` and its integration test can run:

```bash
# Restore SHA-256 locked contract artifacts (required on a clean checkout)
python3 -B tools/contract/setup.py --download-artifacts-only

# Dual-version Python unit & integration suites (zero mandatory external deps)
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.unit.test_telemetry_otlp tests.unit.test_skills
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"

# Zero-dependency Go Witness verification
(cd tools/witness_go && go vet ./... && go test -count=1 ./...)

# Static contracts, kernel freeze chain, and signed archive parity
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-k8s-contracts

# Customizable Web Studio template (Node.js 26 Active LTS + pnpm 12)
(cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
```

> To create the optional `tools/runtime/.venv` (ASGI + Ed25519 + PostgreSQL) using the SHA-256 verified wheel installer (`CPython 3.14` on `Linux x86_64/arm64` only; downloads locked wheels from `files.pythonhosted.org`, verifies byte lengths and SHA-256 digests, then installs without PyPI index resolution), run: `PYTHONPATH=src:spec/contract/source_inputs python3 -B tools/runtime/install_a2_container_wheels.py --lock-file tools/runtime/requirements.a3.lock.json --venv-dir tools/runtime/.venv`. See [Verification & Audit Guide](docs/VERIFICATION.md) and [Project Status](STATUS.md) for details.

---

## Architecture Discipline & References

Veronica enforces the one-way authority hierarchy `Blueprint -> Contract -> Application -> Module`. Blueprints define domain invariants, contracts formalize machine-checkable behavior, and application/module layers strictly consume locked upstream definitions without weakening gates or formal approval markers (see [plans/README.md](plans/README.md)). Open protocol standards and design context are documented in [References](docs/REFERENCES.md).

---

## Security & License

- **Security Policy**: See [SECURITY.md](SECURITY.md) ([简体中文](SECURITY.zh-CN.md)) for supported scope, private vulnerability disclosure guidance, and production hardening checklists.
- **License**: Released under the [MIT License](LICENSE).
