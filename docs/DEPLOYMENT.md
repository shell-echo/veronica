<p align="right"><a href="DEPLOYMENT.md"><strong>English</strong></a> · <a href="DEPLOYMENT.zh-CN.md">简体中文</a></p>

# Deployment & Operations Guide

This guide covers containerized deployment with Docker Compose and PostgreSQL 18, Kubernetes manifests, zero-downtime Ed25519 key rotation, backup/erasure semantics, and health/observability endpoints.

---

## 1. Docker Compose Deployment (ASGI + Ed25519 + PostgreSQL 18)

The root `compose.yaml` runs the production-like **PostgreSQL 18 + Ed25519** stack (built from `Dockerfile` `--target a3`). Provide a strong database password and the host path to your Ed25519 public keyring before starting:

```bash
export VERONICA_POSTGRES_PASSWORD='<strong-password>'
export VERONICA_ED25519_PUBKEYS_FILE=/path/to/ed25519_pubkeys.json
docker compose up -d --build
docker compose ps
```

### Container Hardening & Overlays
- **Multi-Target `Dockerfile`**: Supports `core` (pure stdlib), `a2` (ASGI + Ed25519), and `a3` (ASGI + Ed25519 + PostgreSQL 18). All Veronica app containers run as non-root `USER veronica` (`10001`), `read_only: true`, `cap_drop: [ALL]`, and `no-new-privileges:true`.
- **Specialized Compose Profiles (`deploy/compose/`)**: Includes `five-process.yaml`, `multitenant.yaml`, `a2.yaml`, and the Four-SPA Web Studio overlay `studio.yaml`.
- **Adding Web Studio Without Modifying `compose.yaml`**:
  ```bash
  docker compose -f compose.yaml -f deploy/compose/studio.yaml up -d --build
  ```
  `apps/web/Dockerfile` compiles all **four Vite 8 SPAs** (`studio`, `tenant-console`, `control-plane`, `public-surfaces`) and runs the zero-dep standalone Node 26 BFF (`node server/standalone/cli.ts`, non-root UID `10001`, liveness probe `GET /healthz`). Optional plugin packs use build-time `VITE_VERONICA_PLUGIN_PACKS`; origins and platform-API toggles (`VERONICA_ISOLATED_PREVIEW_ORIGIN`, `CONTROL_PLANE_URL`, `BFF_ENABLE_PLATFORM_API`) are injected at runtime via `GET /api/config`.

### Key CLI Flags & Environment Variables

| Setting | Type | Purpose |
| :--- | :--- | :--- |
| `--data-dir` | CLI flag | Local persistent directory path (e.g., `/var/lib/veronica`) |
| `--modules-root` | CLI flag | Built-in governed module directory path (e.g., `/app/modules`) |
| `--ed25519-pubkeys-file` | CLI flag | Ed25519 multi-key JSON keyring loaded at startup |
| `--platform-admin-policy-file` | CLI flag | Platform Admin RBAC policy JSON enabling `/v1/platform/*` (fails closed `403` when unset) |
| `--require-registered-tenant` | CLI flag | Rejects unregistered `tenant_id` values with HTTP `404` |
| `VERONICA_AGENT_POSTGRES_DSN` (or `VERONICA_POSTGRES_DSN`) | Env var | PostgreSQL 18 DSN unifying Agent tables, Control Plane state, WorkOrder snapshots, module lifecycle, and WAL-logged anti-replay nonces |
| `VERONICA_LLM_BASE_URL` / `VERONICA_LLM_API_KEY` | Env var | Fallback OpenAI-compatible inference URL and key (falls back to deterministic Stub when unset; set `VERONICA_REQUIRE_EXTERNAL_LLM=1` in production to fail closed) |
| `VERONICA_MAX_CACHED_AGENT_RUNNERS` | Env var | Per-process tenant LRU cache cap for Agent Runners (default `64`) |
| `VERONICA_MODULE_EXECUTION_ISOLATION` | Env var | `subprocess` (default: stripped env, timeout, output cap, process-group reaping) or `in_process` (audited built-ins only) |
| `VERONICA_WORKSPACE_SEARCH_ROOT` | Env var | Explicit jail root for `workspace_search_module` (fails closed when unset) |
| `VERONICA_POSTGRES_PASSWORD` / `VERONICA_ED25519_PUBKEYS_FILE` | Compose vars | Required by `compose.yaml` to initialize PostgreSQL and mount the keyring read-only |

> **Important Operational Guards**
> - **Nonce Table Durability**: In PostgreSQL mode, `veronica_replay_nonces` is WAL-logged (`LOGGED`) by default and checked at signed startup and `/ready`. Upgrading an older `UNLOGGED` table requires running `ALTER TABLE veronica_replay_nonces SET LOGGED;` once (or opting out via `VERONICA_POSTGRES_NONCE_UNLOGGED=1`).
> - **Zero Plaintext Provider Secrets**: Dynamic Control Plane providers store only env var names (`VERONICA_LLM_KEY_*`, `*_API_KEY`, `*_LLM_KEY`, or `VERONICA_ALLOWED_PROVIDER_KEY_ENV_VARS`), never plaintext keys.
> - **No Placeholder Keys**: All-zero placeholder Ed25519 keys, malformed hex keys, and symlinked keyrings are rejected fail-closed at startup.
> - **Streaming & WebSocket Scope**: Stdlib HTTP and ASGI serve HTTP + SSE with bounded concurrency (`429`) and shutdown draining. `MultiTenantAsgiAdapter` also supports ASGI WebSocket (requiring an external WebSocket-capable ASGI server, as locked optional wheels omit `websockets`/`wsproto`).

---

## 2. Kubernetes Deployment (`deploy/k8s/`)

`deploy/k8s/` provides 5 hardened baseline manifests (`configmap.example.yaml`, `deployment.yaml`, `service.yaml`, `pdb.yaml`, `networkpolicy.yaml`). Provision the target `Namespace` and real credentials (`Secret` `veronica-a3-secrets`) out-of-band.

### Pre-Flight Checklist
1. Populate real Ed25519 public keys in your keyring `ConfigMap` (or KMS/Vault projection).
2. Inject the real `VERONICA_AGENT_POSTGRES_DSN` via Kubernetes `Secret`.
3. Update the container image reference in `Deployment` for your registry (build via `docker build --target a3 -f Dockerfile .`; `deploy/k8s/README.md` retains historical `Dockerfile.a3` wording to preserve the hashed Kubernetes contract set).

> **Multi-Replica Shared State**: When `VERONICA_AGENT_POSTGRES_DSN` is set, Agent state, WorkOrders, modules, and anti-replay nonces synchronize across PostgreSQL using advisory locks (`pg_advisory_lock`) for stateless multi-replica Kubernetes deployments. For the optional 3-boundary preview stack, see [deploy/k8s-preview/README.md](../deploy/k8s-preview/README.md).

---

## 3. Zero-Downtime 3-Phase Ed25519 Key Rotation

Because `serve-asgi` loads `--ed25519-pubkeys-file` at startup, rotate keys in three rolling steps:

1. **Phase 1 (Single Key)**: Keyring contains active key `k1`. Clients sign with `k1`.
2. **Phase 2 (Dual Key + Rolling Restart)**: Atomically update the keyring / `ConfigMap` to contain both `k1` and `k2`, roll pods (`kubectl rollout restart deployment/veronica-a3`), then switch clients to `k2`.
3. **Phase 3 (Revoke Old Key + Rolling Restart)**: Once all clients use `k2`, remove `k1` and run a second rolling restart so any remaining `k1` requests immediately return `401`.

---

## 4. Backup, Recovery & Data Erasure

### PostgreSQL Backup & Restore

```bash
pg_dump --format=custom --file=veronica-agent.dump "$VERONICA_AGENT_POSTGRES_DSN"
pg_restore --clean --if-exists --dbname="$TARGET_POSTGRES_DSN" veronica-agent.dump
```

After restoring, export snapshots via `GET /v1/tenants/{tenant}/agent/audit` and verify integrity offline with Python or Go Witness ([Verification Guide](VERIFICATION.md)).

### SQLite Local Data Directory
- For single files, use SQLite's online `Connection.backup()` API followed by `PRAGMA quick_check` — **never `cp` live SQLite files** while writes are active.
- Pause writes or drain traffic before taking directory/volume snapshots when point-in-time consistency is needed across multiple domain databases.

### Data Erasure Guarantees
- **SQLite**: Session deletion enables `PRAGMA secure_delete = ON`, purges the entire branching session tree, writes a tamper-evident tombstone, and verifies `PRAGMA wal_checkpoint(TRUNCATE)`. If an active reader blocks WAL truncation, deletion fails closed and reports `sqlite-logical-delete-checkpoint-pending` until retried after the reader releases.
- **PostgreSQL**: Deletion clears stored prompts, reasoning traces, and tree entries inside a transaction with a tamper-evident logical tombstone (`postgresql-logical-delete-tombstone`). Reclaiming historical MVCC tuples and backup snapshots relies on database `VACUUM` and backup retention policies.

---

## 5. Health Probes & Observability

- **Liveness (`GET /health`)**: Returns HTTP `200` on both stdlib HTTP and ASGI (query strings like `/health?probe=1` are supported).
- **Readiness (`GET /ready`)**: Validates writable storage, SQLite/PostgreSQL connectivity (including `veronica_replay_nonces` durability), and reports `llm_provider_mode` (`stub` / `external`). Returns `503` if any dependency is unhealthy.
- **Metrics (`GET /metrics?format=prometheus`)**: Signature-authenticated when auth is enabled. Exports aggregate HTTP, auth (`401`/`403`), WorkOrder, module, Agent, stream-concurrency, and OTLP telemetry counters with **zero PII** (no tenant IDs, principals, prompts, or reasoning content).
- **Optional OTLP & Langfuse v4 Traces (`partial`)**: Disabled by default (`VERONICA_OTLP_EXPORT_ENABLED=false`) and strictly non-authoritative. Use `deploy/compose/observability.langfuse.yaml` for isolated local Langfuse v4 (`4.107.0`) + ClickHouse (`26.3.87.14`), or `deploy/compose/observability.otlp.yaml` for external Langfuse Cloud / OTel Collectors ([OTLP & Langfuse Guide](OBSERVABILITY_OTLP_LANGFUSE.md)).
