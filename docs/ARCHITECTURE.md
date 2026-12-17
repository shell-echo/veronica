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
| **Clients & Protocols** | `src/veronica/workbench_ui.py`, `src/veronica/adapters/openai_gateway_boundary.py`, `src/veronica/adapters/mcp_server_boundary.py` | Zero-CDN `/ui` console with strict CSP, non-streaming OpenAI Chat Completions subset proxy, and MCP HTTP/`stdio` host |
| **Gateway & Access Control** | `src/veronica/adapters/http_boundary.py`, `src/veronica/adapters/ed25519_boundary.py`, `src/veronica/adapters/signature_boundary.py`, `src/veronica/adapters/rbac_boundary.py` | HTTP/ASGI adaptation, HMAC-SHA256 & 3-phase Ed25519 signature verification, anti-replay Nonce enforcement, RBAC authorization, `/health`, `/ready`, `/openapi.json`, zero-PII `/metrics` |
| **Governed Runtime** | `src/veronica/tenant_runtime.py`, `src/veronica/first_loop_runtime.py`, `src/veronica/governed_agent_runner.py`, `src/veronica/module_host.py` | Per-tenant/principal isolation, 8-step WorkOrder execution, bounded Agent LRU cache + re-entrant shutdown lease drain, combined token budget breaker, crash reconciliation, module manifest/SHA-256 lifecycle |
| **Persistence Adapters** | `src/veronica/adapters/store_boundary.py`, `src/veronica/adapters/platform_state_boundary.py`, `src/veronica/adapters/postgres_store_boundary.py` | Local SQLite WAL (17 WorkOrder DBs + 4 Agent DBs + `secure_delete` & `erasure_proof_version`) and distributed PostgreSQL 16 (5 Agent tables, shared CAS snapshots, `pg_advisory_lock` fencing, WAL-logged replay nonces) |
| **Contracts & Dual Witness** | `spec/`, `src/veronica/*verifier*.py`, `tools/witness_go/` | Executable contract suites, Python offline verifiers, and zero-dependency Go Witness (13 commands, strict UTF-16 surrogate & 4300-digit canonical JSON parity) |

---

## RBAC Role & Permission Matrix

When `--rbac-policy-file` / `VERONICA_RBAC_POLICY_FILE` is configured, Veronica enforces explicit per-role permissions alongside mandatory tenant scoping:

| Capability | `tenant_admin` | `agent_operator` | `auditor` |
| :--- | :---: | :---: | :---: |
| Read WorkOrders | ✓ | — | ✓ |
| Execute WorkOrders | ✓ | — | — |
| Audit WorkOrders | ✓ | — | ✓ |
| Discover / Read Modules | ✓ | — | ✓ |
| Admit / Deprecate / Revoke Modules | ✓ | — | — |
| Invoke Admitted Modules | ✓ | ✓ | — |
| Audit Modules | ✓ | — | ✓ |
| Read Agent Grants | ✓ | ✓ | ✓ |
| Manage Agent Grants | ✓ | — | — |
| Execute Agent Turns & Erase Sessions | ✓ | ✓ | — |
| Audit Agent Ledger & Erasure | ✓ | ✓ | ✓ |

Note that `agent_operator` holds `module:invoke` (used by Agent tool calls and MCP `tools/call`) without holding `module:read` (used by module listing and MCP `tools/list`).

---

## Persistence & Consistency Model

- **WorkOrder Independent Stores**: Each WorkOrder spans 17 independent domain SQLite databases under strict owner metadata integrity (`workorder_owner.json`). Shared snapshots validate non-empty SQLite magic headers, hold `SHARED` read transactions across fast-path captures, and fall back to SQLite's `Online Backup` API + `PRAGMA quick_check` whenever concurrent writes or WAL shifts occur.
- **Agent Split-Commit Crash Reconciliation (`BP03R1` ↔ `BP01`)**: Usage entries (`BP03R1`) and turn receipts (`BP01`) are persisted in separate domain stores with pending intent markers committed beforehand so partial crashes reconcile idempotently on subsequent turns or audit exports.
- **Proof-Versioned Session Erasure**: SQLite session deletion persists `state='deleted'` (`erasure_checkpoint_verified=0`, `erasure_proof_version=0`) with `PRAGMA secure_delete = ON`, fails closed if an active reader blocks `PRAGMA wal_checkpoint(TRUNCATE)`, reports `sqlite-logical-delete-checkpoint-pending` until retried after reader release, and demotes legacy or intermediate migrations lacking `erasure_proof_version` back to pending until re-verified. PostgreSQL executes atomic message/prompt clearing with tamper-evident logical tombstones (`postgresql-logical-delete-tombstone`).
- **Multi-Replica PostgreSQL Option A3**: Uses `pg_advisory_lock` per tenant/workorder for cross-replica fencing, optimistic CAS versioning for shared WorkOrder/Module snapshots, and `pg_advisory_xact_lock` for bounded Nonce capacity. Startup checks validate `veronica_replay_nonces` durability (failing closed on un-migrated `UNLOGGED` tables).

---

## Key Security Invariants

1. **Zero Mandatory Core Dependencies**: Core Python runtime (`pyproject.toml`) and `tools/witness_go/` (`go.mod`) require zero third-party packages; `uvicorn`, `cryptography`, `httpx`, and `asyncpg` stay cleanly behind adapter imports.
2. **Fail-Closed Startup & Shutdown**: Invalid HMAC secrets are validated before creating PostgreSQL Nonce workers; invalid Ed25519 placeholder keys, symlinks, un-migrated `UNLOGGED` Nonce tables in signed mode, missing external LLM URLs (when `VERONICA_REQUIRE_EXTERNAL_LLM=1`), or probe unlink failures refuse readiness or startup without leaking threads or connections.
3. **Graceful In-Flight Operation Drain**: `MultitenantPlatformRuntime.close()` rejects new callers immediately while draining already-admitted operations (including nested tool loops) under re-entrant thread leases before closing cached runners, module hosts, runtimes, and shared stores once.
4. **Honest Governance Boundaries**: Automated self-checks emit verifiable candidate reports without flipping `FORMAL_CONTRACT_GATE_PASSED`, `APPLICATION_DEPENDENCY_LOCK_PASSED`, `PLATFORM_INTEGRATION_GATE_PASSED`, or `PRODUCTION_APPROVED`.
