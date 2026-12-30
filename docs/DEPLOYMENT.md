<p align="right"><a href="DEPLOYMENT.md"><strong>English</strong></a> · <a href="DEPLOYMENT.zh-CN.md">简体中文</a></p>

# Deployment & Operations Guide

Veronica provides hardened container baselines, PostgreSQL 18 persistence, Kubernetes production manifests, zero-downtime key rotation, backup/restore procedures, and observability probes.

## 1. Docker Compose Deployment (ASGI + PostgreSQL 18)

The repository provides a unified multi-target `Dockerfile` (non-root UID `10001`, read-only rootfs compatible, targets `core`, `a2`, and `a3`) and defaults the root `compose.yaml` to the PostgreSQL 18 + Ed25519 production-like stack (`Dockerfile` target `a3`). Provide a strong database password and the host path to your Ed25519 public keyring file before starting:

```bash
export VERONICA_POSTGRES_PASSWORD='<strong-password>'
export VERONICA_ED25519_PUBKEYS_FILE=/path/to/ed25519_pubkeys.json
docker compose up -d --build
docker compose ps
```

Additional specialized Compose manifests (`five-process.yaml`, `multitenant.yaml`, `a2.yaml`, and the Web Studio overlay `studio.yaml`) live under `deploy/compose/`. Across all Compose definitions, Veronica application containers enforce non-root `USER veronica` (`10001`), `read_only: true`, `cap_drop: [ALL]`, and `no-new-privileges:true` (the optional Web Studio container in `apps/web/Dockerfile` compiles the three Vite 8 SPAs — `studio`, `control-plane`, `public-surfaces` — and runs the zero-external-dep standalone Node.js 26 BFF `node server/standalone/cli.ts` on `node:26-alpine` as non-root UID `10001` with liveness probe `GET /healthz`, build-time `VITE_VERONICA_PLUGIN_PACKS` opt-in, and runtime `VERONICA_ISOLATED_PREVIEW_ORIGIN` / `CONTROL_PLANE_URL` / `BFF_ENABLE_PLATFORM_API` configuration via `GET /api/config`; the `postgres:18-alpine` service in `compose.yaml` uses standard upstream Postgres image settings and dedicated persistent database storage). To layer the Web Studio multi-SPA stack on top of the default PostgreSQL + Ed25519 Compose stack without modifying root `compose.yaml`, run `docker compose -f compose.yaml -f deploy/compose/studio.yaml up -d --build`.

Key CLI flags and environment variables:

| Setting | Type | Description |
| :--- | :--- | :--- |
| `--data-dir` | CLI flag | Local persistent directory path (for example `/var/lib/veronica`) |
| `--modules-root` | CLI flag | Governed module directory path (for example `/app/modules`) |
| `--ed25519-pubkeys-file` | CLI flag | Path to the Ed25519 multi-key JSON file loaded at process startup |
| `--platform-admin-policy-file` | CLI flag | Optional JSON Platform Admin RBAC policy (`veronica-platform-admin-policy-v1`) enabling `/v1/platform/*` (fails closed `403` when unset) |
| `--require-registered-tenant` | CLI flag | Fail closed with HTTP `404` when a `tenant_id` is not registered in the Control Plane tenant registry |
| `VERONICA_AGENT_POSTGRES_DSN` (or `VERONICA_POSTGRES_DSN`) | Env var | PostgreSQL DSN unifying the 10 Agent tables, Control Plane tables (`tenants`, `rbac_policies`, `model_providers`, `platform_audit_log`), WorkOrder online backup snapshots, governed module lifecycle, and distributed anti-replay Nonce table (WAL-logged by default). Under Ed25519 or HMAC auth, `serve-asgi` / `serve-multitenant` validate/initialize `veronica_replay_nonces` at startup, `/ready` validates any existing table in PostgreSQL mode, and first access remains fail-closed. Upgrading an existing `UNLOGGED` table requires running `ALTER TABLE veronica_replay_nonces SET LOGGED;`, or opting in explicitly via `VERONICA_POSTGRES_NONCE_UNLOGGED=1`. |
| `VERONICA_LLM_BASE_URL` / `VERONICA_LLM_API_KEY` | Env var | Default external OpenAI-compatible inference URL and secret key (used as fallback when no dynamic Control Plane `model_providers` entry matches). Falls back to the deterministic Stub adapter when unset; set `VERONICA_REQUIRE_EXTERNAL_LLM=1` in production to fail closed at startup if unset. Dynamic Control Plane providers store only env var names (`VERONICA_LLM_KEY_*`, `*_API_KEY`, `*_LLM_KEY`, or explicit `VERONICA_ALLOWED_PROVIDER_KEY_ENV_VARS`)—never plaintext keys. |
| `VERONICA_MAX_CACHED_AGENT_RUNNERS` | Env var | Bounded per-process tenant LRU cache limit for Agent Runners (default `64`) |
| `VERONICA_MODULE_EXECUTION_ISOLATION` | Env var | `subprocess` (default: stripped env, timeout, output limits, and process-group reaping) or `in_process` (explicit in-process execution for audited built-in modules) |
| `VERONICA_WORKSPACE_SEARCH_ROOT` | Env var | Explicit jail root for `workspace_search_module` (fails closed when unset) |
| `VERONICA_POSTGRES_PASSWORD` | Compose var | Required by `compose.yaml` to initialize PostgreSQL and assemble `VERONICA_AGENT_POSTGRES_DSN` |
| `VERONICA_ED25519_PUBKEYS_FILE` | Compose var | Required by `compose.yaml`; bind-mounts the host keyring read-only |

> **Streaming, WebSocket & Backpressure Boundaries**: Pure-stdlib HTTP (`serve-multitenant`) and optional ASGI (`serve-asgi`) serve HTTP + SSE with bounded per-tenant and global concurrent stream limits (`429`) and bounded shutdown draining (`RUNNING -> DRAINING -> CLOSED`). `MultiTenantAsgiAdapter` also implements ASGI `scope['type'] == 'websocket'` with pre-accept `Origin`, query-secret, concurrent-stream, and `X-Veronica-Sig-Version: 2` enforcement; note that locked optional ASGI/PostgreSQL `requirements.*.lock.json` wheel manifests omit `websockets`/`wsproto`, so live network WebSocket listeners require supplying an ASGI server package supporting WebSocket transport. Real-time WebRTC media/DataChannel negotiation stays isolated behind an external **Realtime Session Broker** boundary.

> Never configure all-zero placeholder Ed25519 keys in production. The key loader rejects placeholder keys, non-64-char lowercase hex keys, and symlinked keyring files fail-closed.

## 2. Kubernetes Deployment (`deploy/k8s/`)

`deploy/k8s/` ships 5 core baseline manifests plus operational notes (`configmap.example.yaml`, `deployment.yaml`, `service.yaml`, `pdb.yaml`, `networkpolicy.yaml`). Target `Namespace` and real credentials (`Secret` `veronica-a3-secrets`) are provisioned out-of-band by cluster operators.

Pre-flight checklist:

1. Populate real Ed25519 public keys in your keyring `ConfigMap` or external KMS/Vault projection.
2. Inject the real `VERONICA_AGENT_POSTGRES_DSN` via Kubernetes `Secret`.
3. Update the container image reference and pull policy in `Deployment` for your registry (build with `docker build --target a3 -f Dockerfile .`; `deploy/k8s/README.md` retains historical `Dockerfile.a3` wording inside the hashed K8s contract set).

> **Multi-Replica Shared State**: With `VERONICA_AGENT_POSTGRES_DSN` (or `VERONICA_POSTGRES_DSN`), Agent grants/sessions/audit, WorkOrder state, module lifecycle, and anti-replay nonces synchronize across PostgreSQL with `pg_advisory_lock` fencing for stateless multi-replica Kubernetes deployments.

## 3. Zero-Downtime 3-Phase Ed25519 Key Rotation

Because `serve-asgi` loads `--ed25519-pubkeys-file` at startup, execute rotation in three rolling phases:

1. **Phase 1 (Single Key)**: Keyring contains only active key `k1`. Clients sign requests with `k1`.
2. **Phase 2 (Dual Key + Rolling Restart)**: Atomically update the keyring / `ConfigMap` to contain both `k1` and `k2`, roll pods (`kubectl rollout restart deployment/veronica-a3`), then cut clients over to `k2`.
3. **Phase 3 (Revoke Old Key + Rolling Restart)**: Once all callers sign with `k2`, remove `k1` from the keyring and perform a second rolling restart so subsequent `k1` requests return `401`.

## 4. Backup, Recovery & Erasure Semantics

### PostgreSQL (Shared & Agent Persistent State)

Use standard logical dump and restore for consistent recovery up to the backup point:

```bash
pg_dump --format=custom --file=veronica-agent.dump "$VERONICA_AGENT_POSTGRES_DSN"
pg_restore --clean --if-exists --dbname="$TARGET_POSTGRES_DSN" veronica-agent.dump
```

After restore, export snapshots via `GET /v1/tenants/{tenant}/agent/audit` and verify byte-exact integrity offline with the Python CLI or Go Witness (see [Verification & Audit Guide](VERIFICATION.md)).

> **Data Erasure Guarantees**: In local SQLite mode, session deletion sets `deletion_state='deleting'` -> `'deleted'`, enables `PRAGMA secure_delete = ON`, purges the full branching session tree and entries while writing a v2 tombstone (`veronica-bp03r2-session-tree-tombstone-v2`), and requires both `PRAGMA wal_checkpoint(TRUNCATE)` verification and persisted `erasure_proof_version` proof before returning `sqlite-secure-delete-and-wal-checkpoint`. If an active reader blocks WAL truncation, `delete_session` fails closed and queries return `sqlite-logical-delete-checkpoint-pending` until retried after reader release; historical upgrades (both direct from legacy schemas and across intermediate unversioned migrations) reset un-proven deleted tombstones to `pending` until re-verified. In PostgreSQL mode, deletion clears stored prompts, `reasoning_content`, and tree messages with tamper-evident v2 logical tombstones (`postgresql-logical-delete-tombstone`); reclaiming historical MVCC tuples and snapshots requires database `VACUUM` and backup retention governance.

### SQLite (Local Data Directory)

Use SQLite's online `Connection.backup()` API followed by `PRAGMA quick_check` for individual files—never `cp` live SQLite files or follow symlinks while writes are active. Pause writes or drain traffic before directory/volume snapshots when cross-database logical point-in-time alignment is needed across the independent stores, then verify offline audit snapshots after restore.

## 5. Health Probes & Observability

- **Liveness (`GET /health`)**: Supported on both stdlib HTTP and ASGI (including query strings such as `/health?probe=1`), returning HTTP `200`.
- **Readiness (`GET /ready`)**: Supported on both stdlib HTTP and ASGI (including `/ready?probe=1`). Validates local writable storage, SQLite or PostgreSQL connectivity (including checking pre-existing `veronica_replay_nonces` durability unless opted out), and reports `llm_provider_mode` (`stub` / `external`). Fails closed with HTTP `503` whenever a dependency is unhealthy.
- **Metrics (`GET /metrics?format=prometheus`)**: Authenticated when signature verification is enabled; exports aggregate HTTP counts, `401` auth rejections, `403` isolation blocks, WorkOrder runs, module calls, Agent turns, active/rejected/cancelled stream counters, cached runner count, audit snapshots, and zero-PII OTLP telemetry diagnostics (`veronica_telemetry_enabled`, `veronica_telemetry_config_valid`, `veronica_telemetry_authorizer_configured`, `veronica_telemetry_config_errors_total`, export/auth/timeout/drop breakdown counters) with **strict zero-PII guarantees** (no tenant, principal, `reasoning_content`, or payload labels).
- **Optional OTLP & Langfuse v4 Trace Export (Observability Foundation, `partial`)**: Export is disabled by default (`VERONICA_OTLP_EXPORT_ENABLED=false`) and strictly non-authoritative. Use `deploy/compose/observability.langfuse.yaml` to run an isolated local Langfuse v4 (`4.107.0`) + ClickHouse (`26.3.87.14`) overlay, or `deploy/compose/observability.otlp.yaml` to point `multitenant` at an external Langfuse Cloud, remote self-hosted Langfuse v4/v3, or OTel Collector endpoint. Ordinary `runtime:` traffic remains fail-closed until an authoritative export-governance `TelemetryExportAuthorizer` is injected; see [OTLP Trace & Langfuse Integration Guide](OBSERVABILITY_OTLP_LANGFUSE.md).
