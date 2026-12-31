<p align="center">
  <img src="docs/assets/logo.png" alt="Veronica — Self-Hosted Multi-Tenant AI Agent Platform" width="116" />
</p>

<h1 align="center">Veronica</h1>

<p align="center">
  <strong>Self-hosted multi-tenant AI Agent platform &amp; OpenAI/MCP gateway — with hard token-budget circuit breakers, HITL tool approvals, and cross-language offline audit.</strong><br/>
  Zero-dependency Python 3.14+ core (3.12+ from source) · Independent Go 1.24+ offline verifier · Node 24 LTS+ Four-SPA Web Studio · PostgreSQL 16–18
</p>

<p align="center">
  <a href="https://github.com/shell-echo/veronica/actions/workflows/veronica-ci.yml"><img src="https://github.com/shell-echo/veronica/actions/workflows/veronica-ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/Python-3.14%2B-3776AB?logo=python&logoColor=white" alt="Python 3.14+" />
  <img src="https://img.shields.io/badge/Go-1.24%2B-00ADD8?logo=go&logoColor=white" alt="Go 1.24+" />
  <img src="https://img.shields.io/badge/Node.js-24%2B-339933?logo=node.js&logoColor=white" alt="Node.js 24+" />
  <img src="https://img.shields.io/badge/OpenAI%20%26%20MCP-Compatible-7C3AED" alt="OpenAI & MCP Compatible" />
  <img src="https://img.shields.io/badge/PostgreSQL-16--18-2496ED?logo=postgresql&logoColor=white" alt="PostgreSQL 16-18" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT" /></a>
</p>

<p align="center">
  <a href="README.zh-CN.md">简体中文</a> &nbsp;·&nbsp;
  <a href="#quickstart">Quickstart</a> &nbsp;·&nbsp;
  <a href="#drop-in-openai-sdk-example">OpenAI SDK</a> &nbsp;·&nbsp;
  <a href="docs/EXAMPLES.md">Examples</a> &nbsp;·&nbsp;
  <a href="docs/ARCHITECTURE.md">Architecture</a> &nbsp;·&nbsp;
  <a href="docs/DEPLOYMENT.md">Deployment</a> &nbsp;·&nbsp;
  <a href="STATUS.md">Status</a> &nbsp;·&nbsp;
  <a href="docs/README.md">Docs</a> &nbsp;·&nbsp;
  <a href="https://shell-echo.github.io/veronica">Docs Site</a>
</p>

---

## Why Veronica?

Most self-hosted AI stacks optimize for chat UI convenience or model proxying, leaving tenant boundaries, hard spend stops, tool revocation, and verifiable audit trails as afterthoughts. Veronica enforces them at the runtime boundary:

- **Hard Token Budgets That Fail Closed**: Atomic pre-call reservations and post-call circuit breakers reject overspend (`403`) across concurrent replicas, with crash reconciliation across independent stores instead of best-effort billing logs.
- **Native Three-Tier Multi-Tenancy (`User -> Tenant -> Platform`)**: Strict isolation across end users, customer-facing tenant consoles (grants, modules, sandboxes, preview policies), and platform operations (tenant suspend `423` / archive `410`, dynamic RBAC with anti-lockout, model provider routing, hash-chained audit) — mirrored by four isolated Web SPAs.
- **Governed Tools, MCP & Server-Enforced HITL**: Admit modules by SHA-256 digest, isolate execution in stripped subprocesses, revoke instantaneously (`403`) across Agent runs and MCP (`HTTP` & `stdio`), and gate sensitive actions behind server-side human-in-the-loop (HITL) approvals.
- **Cross-Language Offline Audit (Python + Go)**: Export tamper-evident WorkOrder, module, and 3-store Agent audit snapshots (grants, usage ledger, and turn log) and validate them completely offline using an independent zero-dependency Go binary (`tools/witness_go/`).
- **Zero Mandatory Core Dependencies**: Both the core Python runtime (`dependencies = []`, packaged for Python 3.14+ and runnable from source on 3.12+) and Go 1.24+ Witness verifier use standard libraries only; ASGI, Ed25519, PostgreSQL 16–18, and OTLP/Langfuse adapters stay cleanly behind optional boundaries.

> Unfamiliar with terms like **fail-closed**, **CAS**, **HITL**, **SoD**, or **BFF**? See the plain-language glossary in [docs/TERMINOLOGY.md](docs/TERMINOLOGY.md).

### How Veronica Compares

| Capability | **Veronica** | **Open WebUI** | **Dify** | **LiteLLM** |
| :--- | :--- | :--- | :--- | :--- |
| **Primary Focus** | Governed multi-tenant Agent platform & OpenAI/MCP gateway | Self-hosted chat UI & personal/team workspace | Visual LLM workflow & app builder | Multi-provider LLM proxy & spend gateway |
| **Multi-Tenant Control Plane** | Native 3-tier (**User / Tenant / Platform**) with isolated SPAs, tenant suspend (`423`), dynamic RBAC | User/group roles in a shared UI | Workspace-based multi-user | Org / team / virtual key hierarchy |
| **Token Budget Enforcement** | Atomic pre-call reservation + post-call hard circuit breaker (`403`) + crash reconciliation | Basic usage controls | App/workspace quotas | Budget limits per key/team |
| **Tool Governance & HITL** | SHA-256 admission, instant `403` revocation, MCP HTTP/`stdio`, server-side HITL approval tokens | Tool & MCP plugins | Visual tool nodes & plugins | Passthrough tool calling & guardrails |
| **Tamper-Evident Offline Audit** | Hash-chained ledger + 3-store Agent audit snapshots + independent zero-dep **Go Witness** verifier | Application logs | Execution logs | Spend & request logs |
| **Core Runtime Dependencies** | **Zero** mandatory deps (Python stdlib + Go 1.24+ stdlib); optional PG 16–18 / Ed25519 / Node 24+ Web | Python + Node stack | Python + Node + Postgres + Redis + vector DB | Python + Postgres / Redis |

Choose Veronica when you need self-hosted multi-tenant governance, atomic fail-closed budgets, and independently verifiable audit trails on top of an OpenAI/MCP-compatible core.

---

## Drop-in OpenAI SDK Example

Start Veronica locally with either the zero-config Docker demo (`docker compose -f deploy/compose/demo.yaml up --build`) or the pure-stdlib workbench (`demo-workbench`), then point the standard OpenAI Python SDK at the pre-seeded tenant gateway:

```python
from openai import OpenAI

# Works immediately against `demo-workbench` or `deploy/compose/demo.yaml`
# (Add HMAC/Ed25519 signature headers when server auth is enabled.)
client = OpenAI(
    base_url="http://127.0.0.1:8080/v1/tenants/tenant-demo/openai/v1",
    api_key="grant-ui-1",  # Sent as Authorization: Bearer <grant_id>
    default_headers={
        "X-Veronica-Tenant-Id": "tenant-demo",
        "X-Veronica-Principal-Id": "principal-demo",
    },
)

resp = client.chat.completions.create(
    model="gpt-4o-mini",  # Enforced against grant allowlist (403 otherwise)
    max_tokens=64,        # Atomically reserved against token budget (403 if exceeded)
    messages=[{"role": "user", "content": "Summarize our incident checklist."}],
)
print(resp.choices[0].message.content)
```

Want to exercise live SSE streaming, `403` model allowlists, hard token-budget circuit breakers, cryptographic session erasure, and offline audit verification with **zero `pip install`**? Run the self-contained stdlib demo:

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_openai_sse_demo.py
```

---

## Architecture & Visual Preview

![Veronica System Architecture](docs/assets/architecture.svg)

See [Architecture](docs/ARCHITECTURE.md) for the full layer model, crash reconciliation flow, RBAC matrix, and persistence boundaries.

### Web Studio, Tenant Console, Control Plane & Developer Docs (`apps/web/`)

<table>
  <tr>
    <td width="50%">
      <strong>User Workspace (<code>/chat</code>)</strong><br/>
      <img src="docs/assets/studio-workspace-en.png" alt="Veronica User Workspace" />
    </td>
    <td width="50%">
      <strong>Tenant Console — Agent Grants &amp; Budgets (<code>/tenant</code>)</strong><br/>
      <img src="docs/assets/studio-tenant-console-en.png" alt="Veronica Tenant Console" />
    </td>
  </tr>
  <tr>
    <td width="50%">
      <strong>Platform Control Plane — Tenant Lifecycle (<code>/admin</code>)</strong><br/>
      <img src="docs/assets/studio-control-plane-en.png" alt="Veronica Platform Control Plane" />
    </td>
    <td width="50%">
      <strong>Built-In Zero-CDN Developer Docs (<code>/tenant/api-docs</code>)</strong><br/>
      <img src="docs/assets/studio-developer-docs-en.png" alt="Veronica Built-In Developer Docs" />
    </td>
  </tr>
</table>

See [Live Demos & Runnable Examples](docs/EXAMPLES.md) and [examples/](examples/README.md) for runnable Python demos (OpenAI SSE + budget breaker, dynamic provider routing + RBAC, Office Studio preview + sharing, OTLP/Langfuse v4 tracing) and `apps/web/extensions/` customization recipes.

---

## Quickstart

### 1. Local Zero-Dependency Web Workbench (30 Seconds)

Runs with zero external Python packages (`pyproject.toml` targets Python `3.14+`; pure-stdlib CLI execution from source also works on Python `3.12+`):

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo
```

Open `http://127.0.0.1:8080/ui` to inspect pre-seeded tenant `tenant-demo`, starter grant `grant-ui-1` (2,000 token budget), governed modules, live multi-turn sessions, tamper-evident audit exports, and session erasure.

### 2. Zero-Config Local Docker Demo

Try Veronica in Docker with zero key generation or secret setup using [deploy/compose/demo.yaml](deploy/compose/demo.yaml) (local non-production demo, bound strictly to `127.0.0.1`):

```bash
docker compose -f deploy/compose/demo.yaml up --build
```

Once healthy (override port via `VERONICA_DEMO_PORT`, optional real upstream LLM via `VERONICA_LLM_BASE_URL` + `VERONICA_LLM_API_KEY`):

- **Zero-CDN Workbench**: `http://127.0.0.1:8080/ui`
- **OpenAI-Compatible Gateway**: `http://127.0.0.1:8080/v1/tenants/tenant-demo/openai/v1` (starter grant `grant-ui-1`)
- **Governed MCP HTTP Endpoint**: `http://127.0.0.1:8080/v1/tenants/tenant-demo/mcp` (3 starter modules pre-admitted)
- **OpenAPI 3.1.0 Spec & Probes**: `GET /openapi.json`, `GET /health`, `GET /ready`

### 3. Customizable Four-SPA Web Studio & Control Plane (`apps/web/`)

Requires **Node.js 24 LTS+ (`24` / `26`)** and **pnpm 12+**:

```bash
cd apps/web && pnpm install && pnpm bootstrap
```

Starts a local Veronica runtime with an ephemeral HMAC secret, demo RBAC policies, seeded `acme` tenant, and the **Vite 8 Four-SPA + Standalone Node BFF** suite at `http://127.0.0.1:3000`:

- `/chat` & `/workspace` (`spa/studio`) — SSE chat, Markdown/Artifacts, visual branch tree, server-gated HITL approvals
- `/tenant` (`spa/tenant-console`) — customer-facing tenant administration & tenant-scoped zero-CDN Developer Docs
- `/admin` (`spa/control-plane`) — cross-tenant platform operations, provider routing, RBAC, audit ledger & full Developer Docs
- `/share/:token` & `/p/:token` (`spa/public-surfaces`) — read-only governed shares & isolated mobile media handoffs

Customize branding, business plugins, `/ext/<slug>` pages, and additive HITL rules inside the upgrade-safe `apps/web/extensions/` directory (or start from [apps/web/templates/minimal-app/](apps/web/templates/minimal-app/README.md)). See [Web Developer Guide](docs/WEB_DEVELOPER_GUIDE.md), [Platform Extension Foundation](docs/PLATFORM_EXTENSION_FOUNDATION.md), [Extension SDK Guide](docs/EXTENSION_SDK_GUIDE.md), and [apps/web/README.md](apps/web/README.md).

### 4. Production-Like Multi-Replica Stack (ASGI + Ed25519 + PostgreSQL 16–18)

Bundled Docker Compose uses `postgres:18-alpine`; external managed PostgreSQL `16–18` is wire- and SQL-compatible:

```bash
VERONICA_POSTGRES_PASSWORD='<strong-password>' \
VERONICA_ED25519_PUBKEYS_FILE=/path/to/ed25519_pubkeys.json \
docker compose up --build
```

Layer the Four-SPA Web Studio on top with `docker compose -f compose.yaml -f deploy/compose/studio.yaml up --build`. Key operational endpoints: `GET /health`, `GET /ready`, `GET /openapi.json`, `GET /ui`, and `GET /metrics?format=prometheus` (signature-authenticated). See [Quickstart](docs/QUICKSTART.md) and [Deployment & Operations](docs/DEPLOYMENT.md) for ASGI, MCP `stdio`, key rotation, and Kubernetes manifests.

---

## Core Capabilities

| Area | What Veronica Ships |
| :--- | :--- |
| **Multi-Tenant Control Plane** | Fail-closed `/v1/platform/*` APIs for tenant lifecycle (`active` / `suspended` `423` / `archived` `410`), dynamic RBAC with CAS versioning & anti-lockout, tenant-aware Model Provider Registry (env-var-only secrets, live `/models` probes, deterministic auto-routing & passive circuit breaker), budget freeze/recovery, and hash-chained platform audit ledger |
| **Governed Agent Runtime** | Model allowlists, atomic pre-call budget reservations, hard post-call circuit breakers, split-commit crash reconciliation, tool-call deduplication, cooperative run cancellation, branching DAG sessions with verified full-tree erasure tombstones, and strict `reasoning_content` isolation |
| **OpenAI, Streaming & MCP Gateway** | Governed OpenAI Chat Completions (sync & SSE), Responses API (`/openai/v1/responses`, sync, SSE & ASGI WebSocket), `/agent/ws` ASGI WebSocket, plus MCP JSON-RPC over HTTP and `stdio` (`2025-11-25` through `2024-11-05`) |
| **Governed Modules & Extensions** | SHA-256 module admission, default `subprocess` isolation with process-group reaping, instant `403` revocation, self-describing tool manifests, upgrade-safe `VERONICA_EXTRA_MODULES_DIR` / `VERONICA_EXTRA_SKILLS_DIR` loading, and opt-in build-time official Web plugin packs (`VITE_VERONICA_PLUGIN_PACKS`) |
| **Four-SPA Web Studio & Office Preview** | Node 24 LTS+ + Vite 8 Four-SPA suite + zero-dep standalone Node BFF, OIDC PKCE + native JWKS auth, live RBAC session eviction, built-in zero-CDN Developer Docs, Projects space, composable coding/office sandbox, 20-format three-boundary preview + Collabora Office Studio theme, dynamic anti-leak watermarks, and governed sharing |
| **OTLP Tracing & Langfuse v4 (`partial`)** | Pure-stdlib internal trace pipeline (`src/veronica/telemetry/`) with per-stream isolated ContextVars, `prod_zero_pii` / redacted `dev_whitebox` profiles, fail-closed export authorization, `standard` / `langfuse_v3` / `langfuse_v4` OTLP/HTTP JSON projectors, and optional local or external Compose overlays — see [OTLP Telemetry & Langfuse Integration](docs/OBSERVABILITY_OTLP_LANGFUSE.md) |
| **Operations, HA & Offline Witness** | Non-root read-only containers (`Dockerfile` targets `core`/`a2`/`a3`), PostgreSQL 16–18 shared CAS + `pg_advisory_lock` fencing + WAL-logged replay nonces (bundled Compose: `postgres:18-alpine`), `X-Veronica-Sig-Version: 2` request signing, 3-phase zero-downtime Ed25519 rotation, bounded backpressure (`429`) & graceful drain, K8s baselines (`deploy/k8s/`), zero-PII Prometheus metrics, and 13-subcommand Go 1.24+ Witness offline verifier |

---

## Primary CLI Subcommands

| Command | Purpose |
| :--- | :--- |
| `demo-workbench` | Launch the local zero-dependency Web Workbench (`/ui`) |
| `serve-multitenant` | Run the pure-stdlib multi-tenant HTTP server (optional `--require-hmac`) |
| `serve-asgi` | Run the optional Uvicorn ASGI server (SQLite or PostgreSQL) with Ed25519 or HMAC auth |
| `serve-mcp` | Run the tenant-bound MCP `stdio` JSON-RPC tool host |
| `export-openapi` | Deterministically export the OpenAPI 3.1.0 JSON specification (`--out`, `--compact`) with zero external deps |
| `verify-audit-snapshot` | Offline tamper-evident verification of WorkOrder audit snapshots |
| `verify-module-audit-snapshot` | Offline verification of governed module audit snapshots |
| `verify-agent-audit-snapshot` | Offline verification of 3-store Agent audit snapshots (grants, usage ledger, and turn log) |
| `verify-production-readiness` | 8-check readiness verification (supports `--verify-archived-crypto`) |
| `verify-signed-gate-bundle` | Ed25519 keyring signature & separation-of-duties verification |
| `verify-k8s-contracts` | Static security contract checks across Kubernetes manifests |

See [Verification & Audit Guide](docs/VERIFICATION.md) and [Go Witness Manual](tools/witness_go/README.md) for the complete Python CLI and 13-subcommand Go Witness matrix.

---

## Repository Layout

| Path | Responsibility |
| :--- | :--- |
| `src/veronica/` | Core Python runtime (`pyproject.toml`: `3.14+`, pure-stdlib source compatible with `3.12+`), CLI, Enterprise Control Plane, multi-tenant HTTP/ASGI adapters, Ed25519/HMAC auth, Agent gateway, MCP host, telemetry, and offline verifiers |
| `apps/web/` | Decoupled Node.js 24 LTS+ + Vite 8 Four-SPA Web Studio, Tenant Console, Control Plane, Public Surfaces, zero-dep standalone BFF, built-in Developer Docs, `sdk/index.ts`, and `templates/minimal-app/` |
| `examples/` | Self-contained zero-dependency runnable Python demos (OpenAI SSE + budget breaker, provider routing + RBAC, Office Studio preview, OTLP/Langfuse v4 tracing) |
| `modules/` | Built-in audited governed modules (`echo`, `audit_summary`, `workspace_search`, `json_policy_eval`) |
| `extensions/` | Built-in declarative skills and upgrade-safe downstream module/skill zones (`VERONICA_EXTRA_MODULES_DIR` / `VERONICA_EXTRA_SKILLS_DIR`; see [extensions/README.md](extensions/README.md)) |
| `deploy/` | Production-like root `compose.yaml`, specialized Compose profiles (`deploy/compose/`, incl. local [demo.yaml](deploy/compose/demo.yaml)), Collabora Office theme (`deploy/office/`), on-demand sandbox plugins (`deploy/sandbox/plugins/office/`), and hardened K8s baselines (`deploy/k8s/`) |
| `tools/witness_go/` | Zero-dependency Go 1.24+ offline verifier (13 independent subcommands) |
| `tools/runtime/` | Locked optional ASGI/Ed25519/PostgreSQL wheel manifests (`CPython 3.14`) and SHA-256 verified installer ([tools/runtime/README.md](tools/runtime/README.md)) |
| `tools/contract/` | Locked contract source inputs hydration helper (`--download-artifacts-only` on fresh clones) |
| `spec/` | Unidirectional domain blueprints (`spec/blueprint/`) and executable contracts (`spec/contract/`) |
| `tests/` | Contract conformance, unit, and integration suites across SQLite, PostgreSQL, ASGI, and Go parity |
| `docs/` | Bilingual architecture diagrams, quickstart, deployment, verification, SDK guides, terminology, and references |
| `plans/` | Formal governance sign-off archive and traceability index |

---

## Validation

On a fresh clone, restore the 9 SHA-256 locked contract artifacts first (`tools/contract/artifacts/` is gitignored) so `verify-production-readiness` and full integration suites can run:

```bash
# Restore locked contract artifacts (required on a clean checkout)
python3 -B tools/contract/setup.py --download-artifacts-only

# Python unit & full integration suites (zero mandatory external deps)
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.unit.test_telemetry_otlp tests.unit.test_skills
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"

# Zero-dependency Go Witness verification (Go 1.24+)
(cd tools/witness_go && go vet ./... && go test -count=1 ./...)

# Static Kubernetes security contract checks
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli verify-k8s-contracts

# Customizable Web Studio suite (Node.js 24 LTS+ & pnpm 12+)
(cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
```

> To build the optional `tools/runtime/.venv` (ASGI + Ed25519 + PostgreSQL; `CPython 3.14` on `Linux x86_64/arm64`, SHA-256 verified without PyPI index resolution), see [tools/runtime/README.md](tools/runtime/README.md), [Verification & Audit Guide](docs/VERIFICATION.md), and [Project Status](STATUS.md).

---

## Scope & Governance Boundary

Veronica enforces the unidirectional authority hierarchy `Blueprint (spec/blueprint/) -> Contract (spec/contract/) -> Application (src/veronica/) -> Module (modules/)` and keeps its operational boundaries explicit:

- **Formal Governance Markers**: Automated verifiers emit objective candidate evidence while keeping formal governance flags (`prototype_only=true`, `production_approved=false`) honest and unaltered; see [Project Status](STATUS.md), [Governance Archive Index](plans/README.md), and [References](docs/REFERENCES.md).
- **Module Trust Boundary**: Built-in governed modules run as audited trusted code (`subprocess` isolation by default for stripped env, timeout, output caps, and process-group reaping, or `VERONICA_MODULE_EXECUTION_ISOLATION=in_process` for explicit in-process execution). Hosting hostile untrusted third-party modules requires an external container or microVM boundary.
- **WebSocket Transport**: `MultiTenantAsgiAdapter` implements pure-stdlib ASGI WebSocket (`scope['type'] == 'websocket'`), while the locked optional ASGI/PostgreSQL `requirements.*.lock.json` wheel sets omit `websockets`/`wsproto`, so live network WebSocket transport requires providing an external WebSocket-capable ASGI server; stdlib HTTP serves HTTP and SSE only.

---

## Contributing, Security & License

- **Contributing**: See [CONTRIBUTING.md](CONTRIBUTING.md) for architecture boundaries, runtime prerequisites, and local verification steps.
- **Security Policy**: See [SECURITY.md](SECURITY.md) ([简体中文](SECURITY.zh-CN.md)) for supported trust boundaries, private vulnerability disclosure, and production hardening checklists.
- **License**: Released under the [MIT License](LICENSE).
