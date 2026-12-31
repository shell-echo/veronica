<p align="right"><a href="QUICKSTART.md"><strong>English</strong></a> · <a href="QUICKSTART.zh-CN.md">简体中文</a></p>

# Quickstart

This guide walks through running Veronica locally, launching the zero-CDN Web Workbench, starting stdlib HTTP or ASGI servers, calling OpenAI-compatible and MCP endpoints, and running test suites.

## Prerequisites

- **Core Runtime & Tests**: Python 3.14+ (Python 3.14 locked / 3.15 compatible), **zero third-party dependencies**.
- **Optional Production Stack (ASGI + Ed25519 + PostgreSQL)**: `uvicorn`, `cryptography`, `httpx`, and `asyncpg` in an isolated `tools/runtime/.venv` (not checked into Git; on **Linux `x86_64`/`arm64` with CPython 3.14**, create it from the SHA-256 locked manifests—downloads verified wheels from `files.pythonhosted.org` and installs with `--no-index`—via `PYTHONPATH=src:spec/contract/source_inputs python3 -B tools/runtime/install_a2_container_wheels.py --lock-file tools/runtime/requirements.a3.lock.json --venv-dir tools/runtime/.venv`).
- **Offline Cross-Language Witness (Optional)**: Go 1.26+ (zero external module dependencies).
- **Web Studio & Control Plane Template (Optional)**: Node.js 26+ (Active LTS) and pnpm 12+ (`apps/web/`).

## 1. Launch the Built-In Web Workbench

Start the local demo workbench with zero external dependencies; sample tenants, WorkOrders, and governed modules are initialized automatically:

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli demo-workbench --work-dir /tmp/veronica-demo
```

Open the printed URL (for example `http://127.0.0.1:<port>/ui`) in your browser to:

- Trigger and inspect governed WorkOrders
- Admit, invoke, deprecate, and revoke governed modules
- Issue model + token-budget grants and run multi-turn governed Agent conversations
- Export tamper-evident audit snapshots and exercise session erasure

### 1b. Launch the Customizable Web Studio & Control Plane (`apps/web/`)

With Node.js 26+ (Active LTS) and pnpm 12+:

```bash
cd apps/web && pnpm install && pnpm bootstrap
```

Open `http://127.0.0.1:3000` to experience the **User -> Tenant -> Platform** four-SPA workflow:

- **User Workspace (`/chat`, `/workspace`, `/projects`, `/capabilities`, `/library`)**: end-user live SSE chat, Markdown & code highlighting, CSP-sandboxed Artifacts preview, visual Branch Tree Graph, and server-enforced HITL tool approval gate.
- **Tenant Console (`/tenant`, incl. `/tenant/grants`, `/tenant/modules`, `/tenant/capabilities`, `/tenant/sandboxes`, `/tenant/preview`, `/tenant/applications`, `/tenant/snapshots`, `/tenant/api-docs`)**: isolated customer-facing tenant administration and tenant-scoped interactive **Developer Docs** (Customization Guide + Backend OpenAPI Reference + BFF/SSE protocol; zero platform ops code; remains accessible even when `BFF_ENABLE_PLATFORM_API=0`).
- **Platform Control Plane (`/admin`, incl. `/admin/tenants`, `/admin/capabilities`, `/admin/providers`, `/admin/rbac`, `/admin/budget`, `/admin/audit`, `/admin/api-docs`)**: pure cross-tenant platform operations and full-scope interactive **Developer Docs** (safely lockable behind an internal VPN; legacy `/admin/*` tenant URLs automatically redirect to `/tenant/*`).
- **Public Surfaces (`/share/:token`, `/p/:token`)**: ultra-thin read-only share links and isolated mobile media handoffs.

See [Live Demos & Runnable Examples](EXAMPLES.md) for real screenshots and zero-dependency runnable scripts (`examples/governed_openai_sse_demo.py`, `examples/provider_routing_and_rbac_demo.py`), [Web Developer Guide](WEB_DEVELOPER_GUIDE.md) for split-origin deployment and API discovery, and [apps/web/README.md](../apps/web/README.md) for OIDC PKCE/JWKS SSO and plugin customization.

## 2. Start the Multi-Tenant HTTP Server

### Pure-Stdlib Mode (Zero External Deps, Development & Staging)

```bash
# Local development mode (enforces tenant/principal headers without mandatory HMAC signatures)
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-multitenant \
  --data-dir /tmp/veronica-data \
  --host 127.0.0.1 \
  --port 8080

# HMAC-SHA256 authenticated mode (inject secret via environment variable)
VERONICA_INTERSERVICE_SECRET='<strong-hmac-secret>' \
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-multitenant \
  --data-dir /tmp/veronica-data \
  --host 127.0.0.1 \
  --port 8080 \
  --require-hmac
```

### ASGI + Ed25519 Mode (Production & Containers)

Create an Ed25519 public keyring JSON file `pubkeys.json` (use genuine 64-character lowercase hex Ed25519 public keys; all-zero placeholder keys are rejected fail-closed):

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

## 3. Core HTTP API Overview & OpenAPI Export

Full machine-readable OpenAPI 3.1.0 specifications are served dynamically at `GET /openapi.json`, browsable interactively with zero external CDNs inside the Web Suite at `/tenant/api-docs` (tenant scope) and `/admin/api-docs` (full platform scope, backed by authenticated scope-clamped `GET /api/dev/openapi`), or exported offline with zero third-party dependencies via the CLI:

```bash
# Export deterministic OpenAPI 3.1.0 JSON to stdout or atomically to a file
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.json
# Compact single-line JSON for CI or codegen
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli export-openapi --out openapi.min.json --compact
```

| Endpoint | Purpose |
| :--- | :--- |
| `GET /health` | Liveness probe (supports query parameters such as `/health?probe=1`) |
| `GET /ready` | Storage & database readiness probe (returns `503` when unavailable) |
| `GET /ui` | Embedded zero-CDN management workbench |
| `GET /metrics?format=prometheus` | Zero-PII Prometheus metrics (signature-authenticated when auth is enabled) |
| `POST /v1/tenants/{tenant}/workorders/{id}/run` | Execute a governed WorkOrder |
| `POST /v1/tenants/{tenant}/modules/{name}/admit` | Admit a governed module for a tenant |
| `POST /v1/tenants/{tenant}/modules/{name}/invoke` | Invoke an admitted module |
| `POST /v1/tenants/{tenant}/modules/{name}/revoke` | Immediately revoke a module (`403` fail-closed) |
| `POST /v1/tenants/{tenant}/agent/grants` | Issue a model allowlist and token-budget grant |
| `POST /v1/tenants/{tenant}/agent/sessions/{id}/turns` | Execute a governed Agent session turn (`"stream": true` SSE enforces `X-Veronica-Sig-Version: 2`) |
| `POST /v1/tenants/{tenant}/agent/sessions/{id}/turns/stream` | Execute a governed SSE session turn (`X-Veronica-Sig-Version: 2`) |
| `GET /v1/tenants/{tenant}/agent/sessions/{id}/tree` | Read branching session tree entries and `active_leaf_id` (`X-Veronica-Sig-Version: 2`) |
| `POST /v1/tenants/{tenant}/agent/sessions/{id}/branch` | Switch session `active_leaf_id` across branches with CAS (`X-Veronica-Sig-Version: 2`) |
| `POST /v1/tenants/{tenant}/agent/runs/{run_id}/cancel` | Cooperatively cancel an active Agent run/stream (`X-Veronica-Sig-Version: 2`) |
| `DELETE /v1/tenants/{tenant}/agent/sessions/{id}` | Erase session tree and issue a proof-versioned v2 tombstone |
| `POST /v1/tenants/{tenant}/openai/v1/chat/completions` | Governed OpenAI Chat Completions (sync & SSE `"stream": true`, where streaming enforces `X-Veronica-Sig-Version: 2`; set client `base_url` to `/v1/tenants/{tenant}/openai/v1`) |
| `POST /v1/tenants/{tenant}/openai/v1/responses` | Governed OpenAI Responses API (sync & SSE; `X-Veronica-Sig-Version: 2`; ASGI WebSocket supported at same path) |
| `GET /v1/tenants/{tenant}/agent/ws` | Pure-stdlib ASGI WebSocket endpoint (`turn.create`, `response.create`, `run.cancel`; pre-accept `Origin` & v2 sig checks; external WebSocket server required in prod) |
| `POST /v1/tenants/{tenant}/mcp` | Governed MCP JSON-RPC HTTP tool endpoint (`2025-11-25`..`2024-11-05`, echoes `MCP-Protocol-Version`) |
| `GET /v1/platform/overview` & `/v1/platform/tenants*` | Fail-closed Platform Control Plane tenant registry & lifecycle (`suspend` `423` / `resume` / `archive` `410`, `X-Veronica-Sig-Version: 2`) |
| `GET/PUT /v1/platform/rbac/policy` & `/v1/platform/tenants/{tenant}/rbac/policy` | Dynamic Platform & Tenant RBAC with CAS versioning & anti-lockout (`X-Veronica-Sig-Version: 2`) |
| `GET/POST/PATCH/DELETE /v1/platform/providers*` & `POST .../health` | Tenant-aware Model Provider Registry & Routing (env-var-only key references & live `/models` probes, `X-Veronica-Sig-Version: 2`) |
| `GET/POST /v1/platform/tenants/{tenant}/budget/*` & `GET /v1/platform/audit` | Token budget inspection/recovery/freeze & hash-chained platform audit ledger (`X-Veronica-Sig-Version: 2`) |

> Every `/v1/tenants/{tenant}/...` route validates caller tenant/principal headers (`X-Veronica-Tenant-Id`, `X-Veronica-Principal-Id`). Under HMAC-SHA256 (`--require-hmac` + `VERONICA_INTERSERVICE_SECRET`) or Ed25519 (`--ed25519-pubkeys-file`) modes, request signatures and anti-replay nonces are enforced (`401` / `403` on mismatch), and new streaming/Responses/tree/branch/cancel/WebSocket routes require canonical `X-Veronica-Sig-Version: 2` (`X-Veronica-Signed-Headers`).

## 4. Launch the MCP `stdio` Tool Host

To connect local MCP clients directly over `stdio`:

```bash
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m veronica.cli serve-mcp \
  --data-dir /tmp/veronica-data \
  --modules-root modules \
  --tenant-id tenant-demo \
  --principal-id principal-demo
```

Only modules explicitly admitted for `tenant-demo` appear in `tools/list` and execute in `tools/call`; revoked modules are blocked fail-closed immediately.

## 5. Run the Test Suites

On a clean checkout without cached `tools/contract/artifacts/`, restore the 9 SHA-256 locked contract artifacts first before running tests that exercise `verify-production-readiness`:

```bash
# Restore SHA-256 locked contract artifacts (required on a fresh clone)
python3 -B tools/contract/setup.py --download-artifacts-only

# Core Python unit & full integration suites (zero third-party deps)
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest tests.unit.test_telemetry_otlp tests.unit.test_skills
PYTHONPATH=src:spec/contract/source_inputs python3 -B -m unittest discover -s tests/integration -p "test_*.py"

# Zero-dependency Go Witness test suite
(cd tools/witness_go && go vet ./... && go test -count=1 ./...)

# Web Studio template (Node.js 26 Active LTS + pnpm 12)
(cd apps/web && pnpm install --frozen-lockfile && pnpm test && pnpm typecheck && pnpm build)
```
