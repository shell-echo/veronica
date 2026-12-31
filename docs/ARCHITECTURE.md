<p align="right"><a href="ARCHITECTURE.md"><strong>English</strong></a> · <a href="ARCHITECTURE.zh-CN.md">简体中文</a></p>

# Veronica Architecture

Veronica enforces a strict one-way authority chain separating domain rules, executable contracts, runtime enforcement, and optional infrastructure adapters:

```text
Blueprint (spec/blueprint/) -> Contract (spec/contract/) -> Application (src/veronica/) -> Module (modules/)
```

Upstream blueprints and contracts define isolation boundaries and fail-closed safety rules; application runtimes and built-in modules consume locked upstream contracts without altering formal approval markers (`prototype_only=true`, `production_approved=false`).

---

## System Architecture Diagram

![Veronica System Architecture](assets/architecture.svg)

---

## Governed Execution, Reconciliation & Audit Flows

![Veronica Governed Lifecycle, Crash Reconciliation, and Dual-Language Witness](assets/lifecycle-and-witness.svg)

---

## Layer Responsibilities

| Layer | Key Paths | Core Responsibilities |
| :--- | :--- | :--- |
| **Clients & Protocols** | `apps/web/`, `src/veronica/workbench_ui.py`, `cli.py`, `adapters/openai_gateway_boundary.py`, `adapters/mcp_server_boundary.py` | Four-SPA Web Suite (`studio`, `tenant-console`, `control-plane`, `public-surfaces`) + zero-dep Node 26 BFF with built-in Developer Docs; CLI `export-openapi`; zero-CDN `/ui` workbench; OpenAI Chat/Responses proxy; MCP HTTP/`stdio` host |
| **Gateway & Access Control** | `adapters/http_boundary.py`, `ed25519_boundary.py`, `signature_boundary.py`, `rbac_boundary.py` | HTTP/ASGI/WebSocket adaptation, Sig v2 + HMAC/Ed25519 request signing, anti-replay nonces, three-tier **User → Tenant → Platform** RBAC, backpressure (`429`), probes (`/health`, `/ready`), `/openapi.json`, and zero-PII `/metrics` |
| **Governed Runtime & Control Plane** | `tenant_runtime.py`, `first_loop_runtime.py`, `governed_agent_runner.py`, `adapters/llm_provider_boundary.py`, `module_host.py` | Per-tenant/principal isolation, `/v1/platform/*` Control Plane (tenant lifecycle, dynamic RBAC, provider routing, budget recovery, audit ledger), WorkOrder loop, atomic budget reservations, run cancel, and SHA-256 module lifecycle |
| **Persistence Adapters** | `adapters/control_plane_boundary.py`, `store_boundary.py`, `platform_state_boundary.py`, `postgres_store_boundary.py` | Dual-backend Control Plane stores (SQLite & PostgreSQL 18 parity), domain-isolated local SQLite WAL databases with verifiable erasure, and distributed PostgreSQL 18 with shared snapshots, advisory locks, and WAL-logged nonces |
| **Contracts & Dual Witness** | `spec/`, `src/veronica/*verifier*.py`, `tools/witness_go/` | Machine-checkable contracts, Python offline verifiers, and zero-dep Go Witness (13 subcommands sharing byte-exact canonical JSON rules) |
| **Observability (`partial`)** | `src/veronica/telemetry/`, `adapters/otlp_codec.py`, `langfuse_projection.py`, `otlp_http_sink.py` | Pure-stdlib span core, per-stream context isolation, zero-PII production / redacted dev profiles, fail-open business execution, and fail-closed OTLP/Langfuse export ([guide](OBSERVABILITY_OTLP_LANGFUSE.md)) |

---

## RBAC Role & Permission Matrices

### Tenant RBAC (`--rbac-policy-file` / `VERONICA_RBAC_POLICY_FILE`)

Every tenant request enforces mandatory tenant scoping plus explicit per-role permissions:

| Capability | `tenant_admin` | `agent_operator` | `workorder_operator` | `module_operator` | `auditor` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Read WorkOrders | ✓ | — | ✓ | — | ✓ |
| Execute WorkOrders | ✓ | — | ✓ | — | — |
| Audit WorkOrders | ✓ | — | ✓ | — | ✓ |
| Discover / Read Modules | ✓ | — | — | ✓ | ✓ |
| Admit / Deprecate / Revoke Modules | ✓ | — | — | ✓ | — |
| Invoke Admitted Modules | ✓ | ✓ | — | ✓ | — |
| Audit Modules | ✓ | — | — | ✓ | ✓ |
| Read Agent Grants | ✓ | ✓ | — | — | ✓ |
| Manage Agent Grants | ✓ | — | — | — | — |
| Execute Agent Turns & Erase Sessions | ✓ | ✓ | — | — | — |
| Audit Agent Ledger & Erasure | ✓ | ✓ | — | — | ✓ |

> **Why `agent_operator` has Invoke but not Read on modules**: Agents and MCP `tools/call` can execute already-admitted modules without exposing the full module catalog (`module:read` / MCP `tools/list`).

### Platform Control Plane RBAC (`/v1/platform/*`)

Enabled via `--platform-admin-policy-file` and strictly requiring `X-Veronica-Sig-Version: 2` (fails closed with `403` when unconfigured):

| Capability | `platform_admin` | `platform_auditor` |
| :--- | :---: | :---: |
| Read Platform Overview, Tenants, RBAC Policies & Audit Log | ✓ | ✓ |
| Create / Update / Suspend (`423`) / Resume / Archive (`410`) Tenants | ✓ | — |
| Update Platform & Tenant Dynamic RBAC Policies (CAS + Anti-Lockout) | ✓ | — |
| Read & Probe Providers / Roles / Offerings & Simulate Routing (`platform:provider:read`) | ✓ | ✓ |
| Manage Providers, Model Roles, Offerings & Auto-Routing Rules (`platform:provider:write`) | ✓ | — |
| Inspect & Recover / Freeze Token Budgets (`platform:budget:recover`) | ✓ | — |

---

## Persistence & Consistency Model

### Domain-Isolated WorkOrder Stores
- Each WorkOrder stores its authoritative state in dedicated per-domain SQLite databases bound to an owner integrity record (`workorder_owner.json`).
- Shared snapshots validate non-empty SQLite files under `SHARED` read transactions and automatically fall back to SQLite's Online Backup API + `PRAGMA quick_check` if concurrent writes occur.

### Agent Budget Safety & Crash Reconciliation
- Before calling an LLM, Veronica writes an atomic budget reservation (`agent_budget_reservations`), allocates a monotonic `turn_id` (`agent_turn_seq`), and guards tool calls against duplicate execution (`agent_tool_call_claims`).
- A concurrency lease/epoch guard prevents a slow or crashed worker from overwriting newer turns or bypassing hard budget circuit breakers.
- On restart after a mid-flight crash, the pending turn log reconciles automatically against the usage ledger without double-charging.

### Branching Sessions, Reasoning Isolation & Verifiable Erasure
- **Tree Sessions**: Conversation entries live in an append-only tree (`agent_session_entries`, `parent_entry_id`, `active_leaf_id`) protected by optimistic version checks (CAS) so branching (`POST .../branch`) never corrupts concurrent turns.
- **Reasoning-Trace Isolation**: Model reasoning traces (`reasoning_content`) are strictly isolated and never written to logs, metrics, audit exports, or unrequested API responses.
- **Verifiable Session Erasure**:
  - **SQLite**: Transitions the session through `deleting -> deleted`, enables `PRAGMA secure_delete = ON` to overwrite freed pages, purges the full session tree, writes a tamper-evident tombstone, and verifies `PRAGMA wal_checkpoint(TRUNCATE)`. If an active reader blocks WAL truncation, deletion fails closed and reports `checkpoint-pending` until retried.
  - **PostgreSQL**: Clears prompts, reasoning traces, and tree entries inside a transaction while retaining a tamper-evident logical tombstone (`postgresql-logical-delete-tombstone`).

### Realtime Streaming & External Media Boundaries
- **SSE & ASGI WebSocket**: Pure-stdlib SSE streaming (bounded queue backpressure + disconnect cancellation) works across Chat Completions, Responses API, and Session turns. `MultiTenantAsgiAdapter` also supports pure-stdlib ASGI WebSocket (`Origin`, no query secrets, Sig v2 enforced; production network WS requires a WebSocket-capable ASGI server).
- **Planned External Interactive Boundaries**: Future real-time voice/WebRTC media stays in external **Realtime Session Brokers**, and OS desktop capture/input stays in external **Desktop Control Sandboxes** (with local immediate human stop). Veronica stays the zero-dependency governance plane enforcing leases, budget checkpoints, takeover fencing, and zero raw-media persistence.

### Multi-Replica PostgreSQL 18 HA
- Uses per-tenant/workorder and per-grant PostgreSQL advisory locks (`pg_advisory_lock` / `pg_advisory_xact_lock`) for cross-replica mutual exclusion, CAS versioning for shared snapshots, and WAL-logged anti-replay nonce tables checked at signed startup and `/ready`.

---

## Core Security Invariants

1. **Zero Mandatory Core Dependencies**: Core Python runtime (`pyproject.toml`) and Go Witness (`tools/witness_go/go.mod`) require zero third-party packages; `uvicorn`, `cryptography`, `httpx`, and `asyncpg` stay strictly behind adapter imports.
2. **Fail-Closed Startup & Readiness**: Invalid HMAC secrets, placeholder or symlinked Ed25519 keyrings, un-migrated `UNLOGGED` nonce tables in signed mode, or missing external LLM URLs (when `VERONICA_REQUIRE_EXTERNAL_LLM=1`) refuse startup or readiness cleanly without leaking threads or connections.
3. **Graceful Shutdown Draining (`RUNNING -> DRAINING -> CLOSED`)**: `MultiTenantPlatformRuntime.close()` immediately rejects new traffic, waits up to the drain timeout for in-flight requests and SSE streams to finish, and closes storage only once active leases drain safely.
4. **Honest Governance Boundaries**: Automated self-checks emit verifiable candidate reports without altering formal governance flags (`FORMAL_CONTRACT_GATE_PASSED`, `PRODUCTION_APPROVED`, `prototype_only`).
