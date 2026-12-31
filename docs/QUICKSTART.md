<p align="right"><a href="QUICKSTART.md"><strong>English</strong></a> · <a href="QUICKSTART.zh-CN.md">简体中文</a></p>

# Quickstart

Run Veronica locally in minutes — from the zero-dependency built-in workbench (`/ui`) to the full four-SPA Web Studio, HTTP/ASGI servers, OpenAI/MCP gateways, and test suites.

---

## Prerequisites

| Stack | Requirement | Notes |
| :--- | :--- | :--- |
| **Core Runtime & Tests** | Python 3.14+ (3.15 compatible) | Zero mandatory third-party dependencies |
| **Web Studio & Consoles (Optional)** | Node.js 26+ (Active LTS) & pnpm 12+ | Lives strictly inside `apps/web/` |
| **Go Offline Witness (Optional)** | Go 1.26+ | Zero external module dependencies (`tools/witness_go/`) |
| **ASGI + Ed25519 + PostgreSQL (Optional)** | Isolated `tools/runtime/.venv` | Created via SHA-256 verified wheel installer on Linux `x86_64`/`arm64` (CPython 3.14); see [tools/runtime/README.md](../tools/runtime/README.md) |

---

## 1. Try Veronica Locally

### Option A: Zero-Dependency Built-In Workbench (`/ui`)

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo
```

Open the printed URL (for example `http://127.0.0.1:<port>/ui`) to run governed WorkOrders, admit/invoke/revoke modules, issue Agent budget grants, run multi-turn conversations, export audit snapshots, and test session erasure.

### Option B: Four-SPA Web Studio & Enterprise Consoles (`apps/web/`)

```bash
cd apps/web && pnpm install && pnpm bootstrap
```

Open `http://127.0.0.1:3000` to explore all four isolated SPAs aligned with **User → Tenant → Platform**:

- **User Workspace (`/chat`, `/workspace`, `/projects`, `/capabilities`, `/library`)**: Live SSE chat, Markdown/code highlighting, sandboxed Artifacts preview, branch tree graph, and HITL tool approval prompts.
- **Tenant Console (`/tenant/*`, incl. `/tenant/api-docs`)**: Customer-facing tenant administration (grants, modules, capabilities, sandboxes, preview policies, snapshots) and tenant-scoped **Developer Docs** — zero platform ops code, works even with `BFF_ENABLE_PLATFORM_API=0`.
- **Platform Control Plane (`/admin/*`, incl. `/admin/api-docs`)**: Cross-tenant platform operations (tenants, entitlements, providers/routing, dynamic RBAC, budgets, audit) and full-scope **Developer Docs** (lockable behind an internal VPN).
- **Public Surfaces (`/share/:token`, `/p/:token`)**: Lightweight read-only share links and isolated mobile media handoffs.

See [Live Demos & Examples](EXAMPLES.md) for UI screenshots and runnable Python scripts, and [Web Developer Guide](WEB_DEVELOPER_GUIDE.md) for customization and split-origin deployment.

---

## 2. Start the Multi-Tenant HTTP Server

### Pure-Stdlib Mode (Zero External Deps — Dev & Staging)

```bash
# Local dev mode (checks tenant/principal headers without mandatory HMAC)
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-multitenant \
  --data-dir /tmp/veronica-data \
  --host 127.0.0.1 \
  --port 8080

# HMAC-SHA256 authenticated mode
VERONICA_INTERSERVICE_SECRET='<strong-hmac-secret>' \
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-multitenant \
  --data-dir /tmp/veronica-data \
  --host 127.0.0.1 \
  --port 8080 \
  --require-hmac
```

### ASGI + Ed25519 Mode (Production & Containers)

Create an Ed25519 public keyring JSON file `pubkeys.json` (real 64-char lowercase hex keys; all-zero placeholders are rejected):

```json
{
  "keys": {
    "k1": "<64-hex-lowercase-ed25519-public-key>"
  }
}
```

Start the isolated ASGI server:

```bash
PYTHONPATH=src:spec/contract/source_inputs tools/runtime/.venv/bin/python -B -m veronica.cli serve-asgi \
  --data-dir /tmp/veronica-data \
  --modules-root modules \
  --host 127.0.0.1 \
  --port 8080 \
  --ed25519-pubkeys-file /path/to/pubkeys.json
```

---

## 3. Core HTTP API & OpenAPI Export

Browse the live OpenAPI 3.1.0 schema at `GET /openapi.json` or interactively inside the Web Suite (`/tenant/api-docs` and `/admin/api-docs`), or export it offline with zero dependencies:

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.json
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.min.json --compact
```

### Health & Diagnostics

| Endpoint | Purpose |
| :--- | :--- |
| `GET /health` | Liveness probe (supports query strings such as `/health?probe=1`) |
| `GET /ready` | Storage & database readiness probe (returns `503` when unhealthy) |
| `GET /ui` | Embedded zero-CDN management workbench |
| `GET /metrics?format=prometheus` | Zero-PII Prometheus metrics (signed when auth is enabled) |

### Tenant Core & Agent Runtime

| Endpoint | Purpose |
| :--- | :--- |
| `POST /v1/tenants/{tenant}/workorders/{id}/run` | Execute a governed WorkOrder |
| `POST /v1/tenants/{tenant}/modules/{name}/{admit\|invoke\|revoke}` | Admit, invoke, or instantly revoke (`403`) a governed module |
| `POST /v1/tenants/{tenant}/agent/grants` | Issue a model allowlist and token-budget grant |
| `POST /v1/tenants/{tenant}/agent/sessions/{id}/turns` (`/turns/stream`) | Run a governed Agent turn (sync or SSE; streaming requires Sig v2) |
| `GET .../sessions/{id}/tree` & `POST .../sessions/{id}/branch` | Inspect or switch branching session leaves with CAS (Sig v2) |
| `POST /v1/tenants/{tenant}/agent/runs/{run_id}/cancel` | Cooperatively cancel an active run/stream (Sig v2) |
| `DELETE /v1/tenants/{tenant}/agent/sessions/{id}` | Erase session tree and issue a verifiable tombstone |

### OpenAI-Compatible & MCP Gateways

| Endpoint | Purpose |
| :--- | :--- |
| `POST /v1/tenants/{tenant}/openai/v1/chat/completions` | Governed OpenAI Chat Completions (sync & SSE; set SDK `base_url` to `/v1/tenants/{tenant}/openai/v1`) |
| `POST /v1/tenants/{tenant}/openai/v1/responses` | Governed OpenAI Responses API (sync, SSE & ASGI WebSocket; Sig v2) |
| `GET /v1/tenants/{tenant}/agent/ws` | Pure-stdlib ASGI WebSocket endpoint (`turn.create`, `response.create`, `run.cancel`; Sig v2) |
| `POST /v1/tenants/{tenant}/mcp` | Governed MCP JSON-RPC HTTP endpoint (`2025-11-25`..`2024-11-05`) |

### Platform Control Plane (All Require Sig v2)

| Endpoint | Purpose |
| :--- | :--- |
| `GET /v1/platform/overview` & `/v1/platform/tenants*` | Tenant registry & lifecycle (`suspend` `423` / `resume` / `archive` `410`) |
| `GET\|PUT /v1/platform/rbac/policy` & `/v1/platform/tenants/{tenant}/rbac/policy` | Dynamic Platform & Tenant RBAC with CAS and anti-lockout |
| `GET\|POST\|PATCH\|DELETE /v1/platform/providers*` & `POST .../health` | Model Provider Registry & routing (env-var-only secrets & `/models` probes) |
| `GET\|POST /v1/platform/tenants/{tenant}/budget/*` & `GET /v1/platform/audit` | Budget inspection/recovery/freeze & hash-chained platform audit ledger |

> Every `/v1/tenants/{tenant}/...` request checks `X-Veronica-Tenant-Id` and `X-Veronica-Principal-Id`. Under HMAC or Ed25519 auth, signatures and anti-replay nonces are enforced (`401`/`403` on mismatch), and streaming/tree/cancel/WebSocket/platform routes require `X-Veronica-Sig-Version: 2`.

---

## 4. Launch the MCP `stdio` Tool Host

Connect local MCP clients directly over `stdio`:

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-mcp \
  --data-dir /tmp/veronica-data \
  --modules-root modules \
  --tenant-id tenant-demo \
  --principal-id principal-demo
```

Only modules explicitly admitted for `tenant-demo` appear in `tools/list` and run in `tools/call`; revoked modules fail closed immediately.

---

## 5. Run the Test Suites

On a fresh clone, restore the 9 SHA-256 locked contract artifacts first:

```bash
# 1. Restore locked contract artifacts (required on a clean checkout)
python3 -B tools/contract/setup.py --download-artifacts-only

# 2. Core Python unit & full integration suites (zero third-party deps)
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.unit.test_telemetry_otlp tests.unit.test_skills
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"

# 3. Zero-dependency Go Witness test suite
(cd tools/witness_go && go vet ./... && go test -count=1 ./...)

# 4. Four-SPA Web Studio tests, typecheck & build (Node 26 + pnpm 12)
(cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
```
