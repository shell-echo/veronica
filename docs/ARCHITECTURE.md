<p align="right"><a href="ARCHITECTURE.md"><strong>English</strong></a> · <a href="ARCHITECTURE.zh-CN.md">简体中文</a></p>

# Veronica Architecture

Veronica separates domain authority, executable contracts, runtime enforcement, and optional infrastructure adapters under a strict one-way hierarchy:

```text
Blueprint (spec/blueprint/) -> Contract (spec/contract/) -> Application (src/veronica/) -> Module (modules/)
```

Upstream blueprints and contracts define isolation boundaries and fail-closed invariants; application runtimes and built-in modules consume locked upstream contracts without altering formal approval markers (`prototype_only=true`, `production_approved=false`).

---

## System Architecture Diagram

![Veronica System Architecture](assets/architecture.svg)

---

## Governed Execution, Reconciliation & Audit Flows

![Veronica Governed Lifecycle, Crash Reconciliation, and Dual-Language Witness](assets/lifecycle-and-witness.svg)

---

## Layer Responsibilities

| Layer | Paths | Responsibilities |
| :--- | :--- | :--- |
| **Clients & Protocols** | `apps/web/`, `src/veronica/workbench_ui.py`, `src/veronica/cli.py`, `src/veronica/adapters/openai_gateway_boundary.py`, `src/veronica/adapters/mcp_server_boundary.py` | Decoupled Node.js 26 + Vite 8 Four-SPA Web Suite aligned 1:1 with the **User -> Tenant -> Platform** identity hierarchy (`spa/studio` `/`, `spa/tenant-console` `/tenant/`, `spa/control-plane` `/admin/`, `spa/public-surfaces` `/_public/`) & Standalone Node 26 BFF (`apps/web/`, Sig v2 signing, OIDC PKCE + pure-Node JWKS, HITL gate, `ui-capabilities.manifest.json`, scope-clamped `GET /api/dev/openapi`, built-in zero-CDN interactive Developer Docs at `/tenant/api-docs` & `/admin/api-docs` (4-chapter Customization Guide + OpenAPI Reference + BFF/SSE protocol), 4-tier catalog i18n, copyable `templates/minimal-app/`), zero-dependency CLI OpenAPI 3.1.0 export (`veronica.cli export-openapi`), zero-CDN `/ui` SSE & branch console with strict CSP, OpenAI Chat Completions (sync & SSE) + Responses API (`sync`/SSE/WS) proxy, and MCP HTTP/`stdio` host (`2025-11-25`..`2024-11-05`) |
| **Gateway & Access Control** | `src/veronica/adapters/http_boundary.py`, `src/veronica/adapters/ed25519_boundary.py`, `src/veronica/adapters/signature_boundary.py`, `src/veronica/adapters/rbac_boundary.py` | HTTP/ASGI/WebSocket adaptation, `X-Veronica-Sig-Version: 2` + v1 HMAC-SHA256 & 3-phase Ed25519 verification, anti-replay Nonce enforcement, three-tier RBAC & scope isolation across **User (principal) -- Tenant (business layer) -- Platform Core Layer**, bounded backpressure (`429`), `/health`, `/ready`, `/openapi.json`, zero-PII `/metrics` |
| **Governed Runtime & Control Plane** | `src/veronica/tenant_runtime.py`, `src/veronica/first_loop_runtime.py`, `src/veronica/governed_agent_runner.py`, `src/veronica/adapters/llm_provider_boundary.py`, `src/veronica/module_host.py` | Per-tenant/principal isolation, Platform Control Plane (`/v1/platform/*`: tenant lifecycle, dynamic RBAC CAS + anti-lockout, tenant-aware `RoutingLlmProviderAdapter` & health probes, budget freeze & recovery, hash-chained audit), 8-step WorkOrder execution, bounded Agent LRU cache + `RUNNING -> DRAINING -> CLOSED` lease drain, atomic budget reservations + lease/epoch fencing, tool-call claim deduplication, cooperative run cancel, and module SHA-256 lifecycle |
| **Persistence Adapters** | `src/veronica/adapters/control_plane_boundary.py`, `src/veronica/adapters/store_boundary.py`, `src/veronica/adapters/platform_state_boundary.py`, `src/veronica/adapters/postgres_store_boundary.py` | Dual-backend `ControlPlaneStorePort` (SQLite & PostgreSQL 18 parity for `tenants`, `rbac_policies`, `model_providers`, `provider_circuit_states`, `model_roles`, `model_offerings`, `offering_telemetry_snapshots`, `routing_rules`, `routing_decision_logs`, `control_plane_audit`), local SQLite WAL (17 WorkOrder DBs + 4 Agent DBs, `agent_session_entries` tree, `secure_delete` & `erasure_proof_version`), and distributed PostgreSQL 18 (Agent tables + tree entries/intents/claims, shared CAS snapshots, `pg_advisory_lock`, WAL-logged nonces) |
| **Contracts & Dual Witness** | `spec/`, `src/veronica/*verifier*.py`, `tools/witness_go/` | Executable contract suites, Python offline verifiers, and zero-dependency Go Witness (13 commands, strict UTF-16 surrogate & 4300-digit canonical JSON parity) |
| **Non-Authoritative Observability (`partial`)** | `src/veronica/telemetry/`, `src/veronica/adapters/otlp_codec.py`, `langfuse_projection.py`, `otlp_http_sink.py` | Pure-stdlib internal span core, per-stream isolated ContextVars, closed-domain `prod_zero_pii` & redacted `dev_whitebox` profiles, fail-open business execution, and fail-closed export-authorized OTLP/HTTP JSON export to local or external Langfuse v4/v3 and standard OTLP backends (see [OBSERVABILITY_OTLP_LANGFUSE.md](OBSERVABILITY_OTLP_LANGFUSE.md)) |

---

## RBAC Role & Permission Matrix

When `--rbac-policy-file` / `VERONICA_RBAC_POLICY_FILE` is configured, Veronica enforces explicit per-role permissions alongside mandatory tenant scoping:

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

Note that `agent_operator` holds `module:invoke` (used by Agent tool calls and MCP `tools/call`) without holding `module:read` (used by module listing and MCP `tools/list`).

### Platform Control Plane RBAC (`/v1/platform/*`)

When `--platform-admin-policy-file` is configured (and authenticated via `X-Veronica-Sig-Version: 2`), `/v1/platform/*` enforces an independent platform tier (failing closed with `403` when unconfigured):

| Capability | `platform_admin` | `platform_auditor` |
| :--- | :---: | :---: |
| Read Platform Overview, Tenants, RBAC Policies & Audit Log | ✓ | ✓ |
| Create / Update / Suspend (`423`) / Resume / Archive (`410`) Tenants | ✓ | — |
| Mutate Platform & Tenant Dynamic RBAC Policies (CAS + Anti-Lockout) | ✓ | — |
| Read & Probe Providers / Roles / Offerings & Simulate Routing (`platform:provider:read`) | ✓ | ✓ |
| Manage Providers, Extensible Model Roles & Model Offerings (`platform:provider:write`) | ✓ | — |
| Inspect & Recover / Freeze Token Budgets (`platform:budget:recover`) | ✓ | — |

---

## Persistence & Consistency Model

- **WorkOrder Independent Stores**: Each WorkOrder spans 17 independent domain SQLite databases under strict owner metadata integrity (`workorder_owner.json`). Shared snapshots validate non-empty SQLite magic headers, hold `SHARED` read transactions across fast-path captures, and fall back to SQLite's `Online Backup` API + `PRAGMA quick_check` whenever concurrent writes or WAL shifts occur.
- **Agent Split-Commit Crash Reconciliation (Budget Ledger ↔ Session Turn Log)**: Atomic pre-call budget reservations (`agent_budget_reservations`), monotonic SQL/PG `turn_id` sequences (`agent_turn_seq`), lease/epoch fencing, and atomic tool-call deduplication (`agent_tool_call_claims`) pair with pending turn logs so mid-flight crashes or stale workers reconcile idempotently without double spending or bypassing hard circuit breakers. Pre-existing pending rows from legacy databases migrate conservatively as `'legacy_unknown'` and are reclaimed cleanly.
- **Branching Tree Sessions & Proof-Versioned Full-Tree Cryptographic Erasure (v2)**: Sessions maintain append-only DAG entries (`agent_session_entries`, `parent_entry_id`, `active_leaf_id`) protected by null-safe `version` CAS, incomplete-tool-call branch guards, and tri-split `reasoning_content` isolation (never leaked to logs, metrics, audit exports, or unexposed client responses). SQLite session deletion persists `deletion_state='deleting'` -> `'deleted'` (`erasure_checkpoint_verified=0`, `erasure_proof_version=2`), enables `PRAGMA secure_delete = ON`, fails closed if an active reader blocks `PRAGMA wal_checkpoint(TRUNCATE)`, demotes legacy/intermediate unproven rows safely, purges the entire session tree and entries while writing a v2 tombstone (`veronica-bp03r2-session-tree-tombstone-v2`), and writes `erasure_checkpoint_verified=1` upon checkpoint confirmation. PostgreSQL executes transactional full-tree deletion with tamper-evident v2 tombstones (`postgresql-logical-delete-tombstone`).
- **Realtime Streaming, WebSocket & Controlled WebRTC Broker Boundary**: Pure-stdlib SSE streaming (bounded ASGI `queue.Queue` backpressure + slow-consumer timeouts + cooperative disconnect/cancel propagation) works across Chat Completions, Responses API, and Session turns. `MultiTenantAsgiAdapter` adds pure-stdlib ASGI WebSocket (`scope['type'] == 'websocket'`) with pre-accept `Origin`, forbidden query-secret, concurrent-connection, and `X-Veronica-Sig-Version: 2` enforcement (noting locked optional ASGI/PostgreSQL `uvicorn` wheels omit `websockets`/`wsproto`). Real-time media/DataChannel WebRTC stays decoupled behind an external **Realtime Session Broker** architectural boundary.
- **Planned Interactive Execution Boundary**: Future low-latency voice and desktop-control integrations keep WebRTC/WebSocket media transport in external **Realtime Session Brokers** and OS capture/input/overlay drivers in external **Desktop Control Sandboxes** (with immediate local human-takeover stop independent of network/control-plane ACK). Veronica remains the zero-dependency **Governance Control Plane**—enforcing bounded session leases, shared continuous budget windows/checkpoints (rejecting strict hard-budget claims where unbounded client-direct streams lack enforceable consumption caps), monotonic `ControlEpoch` takeover fencing with one-time `ActionPermit`s, separate observe/guide/input RBAC scopes, and privacy-isolated zero-core-persistence for raw media—subject to upstream `Blueprint -> Contract` governance and independent verification before activation.
- **Multi-Replica PostgreSQL Production-Like Stack**: Uses `pg_advisory_lock` per tenant/workorder and grant-scoped `pg_advisory_xact_lock` for cross-replica fencing, optimistic CAS versioning for shared WorkOrder/Module snapshots, and `pg_advisory_xact_lock` for bounded Nonce capacity. Startup checks validate `veronica_replay_nonces` durability (failing closed on un-migrated `UNLOGGED` tables).

---

## Key Security Invariants

1. **Zero Mandatory Core Dependencies**: Core Python runtime (`pyproject.toml`) and `tools/witness_go/` (`go.mod`) require zero third-party packages; `uvicorn`, `cryptography`, `httpx`, and `asyncpg` stay cleanly behind adapter imports.
2. **Fail-Closed Startup & Shutdown**: Invalid HMAC secrets are validated before creating PostgreSQL Nonce workers; invalid Ed25519 placeholder keys, symlinks, un-migrated `UNLOGGED` Nonce tables in signed mode, missing external LLM URLs (when `VERONICA_REQUIRE_EXTERNAL_LLM=1`), or probe unlink failures refuse readiness or startup without leaking threads or connections.
3. **Graceful `RUNNING -> DRAINING -> CLOSED` Shutdown**: `MultiTenantPlatformRuntime.close(drain_timeout_seconds=...)` transitions immediately to `DRAINING`, rejects new callers fail-closed, waits for active leases and streaming runs up to the bounded timeout, stays safely in `DRAINING` if a deadline expires without tearing down active storage, and closes resources cleanly once drained.
4. **Honest Governance Boundaries**: Automated self-checks emit verifiable candidate reports without flipping `FORMAL_CONTRACT_GATE_PASSED`, `APPLICATION_DEPENDENCY_LOCK_PASSED`, `PLATFORM_INTEGRATION_GATE_PASSED`, or `PRODUCTION_APPROVED`.
