<p align="right"><a href="SECURITY.md"><strong>English</strong></a> · <a href="SECURITY.zh-CN.md">简体中文</a></p>

# Security Policy

## Supported Scope & Trust Boundaries

Security reports apply to the active `main` branch across the following components:

- **Core Runtime & CLI** (`src/veronica/`): multi-tenant / principal isolation, RBAC enforcement, WorkOrder lifecycle, Governed Agent token budget circuit breaking and crash reconciliation, OpenAI proxy subset, MCP HTTP / `stdio` host, and embedded zero-CDN Web Workbench (`GET /ui`).
- **Authentication & Anti-Replay Adapters** (`src/veronica/adapters/`): HMAC-SHA256 verification, 3-phase rotatable Ed25519 keyring validation, and bounded in-memory / SQLite WAL / PostgreSQL replay-nonce stores.
- **Built-in Governed Modules** (`modules/`): declarative SHA-256 manifest admission, dependency closure, cascading `403` revocation, and optional `subprocess` process-group isolation.
- **Deployment Baselines & Offline Witness** (`Dockerfile*`, `compose*.yaml`, `deploy/k8s/`, `tools/witness_go/`): container / Kubernetes security contexts and cross-language audit verifiers.

### Explicit Non-Goals & Honesty Boundaries

- **Trusted vs. Untrusted Module Code**: Built-in modules are audited trusted code. Even with `VERONICA_MODULE_EXECUTION_ISOLATION=subprocess` enabled (stripped environment, timeout, stdout/stderr caps, and process-group reaping via `killpg`), hosting hostile or untrusted third-party modules requires an external OS container, sandbox, or microVM isolation boundary.
- **Governance Status Flags**: Automated checks produce verifiable candidate evidence while preserving honest governance markers (`prototype_only=true`, `production_approved=false`; see [plans/README.md](plans/README.md)).
- **PostgreSQL Erasure Semantics**: SQLite mode verifies `PRAGMA secure_delete = ON`, WAL truncation proofs (`sqlite-secure-delete-and-wal-checkpoint`), and persisted `erasure_proof_version`; PostgreSQL mode performs atomic content clearing and logical tombstones (`postgresql-logical-delete-tombstone`), leaving historical MVCC tuple reclamation and backup purging to database `VACUUM` and snapshot retention policy.

---

## Reporting a Vulnerability

**Please do not disclose unpatched security vulnerabilities in public issues, pull requests, or discussions.**

If you discover a potential vulnerability:

1. Submit a **private report** through the repository's private security advisory workflow or directly to the project maintainers via an authorized private channel.
2. Include clear details so maintainers can reproduce and validate the issue safely:
   - Affected component, file path, or CLI/API surface (and branch/version).
   - Impacted trust boundary (for example tenant/principal isolation bypass, RBAC escalation, signature/nonce replay, snapshot integrity, SSRF/redirect, path traversal, or resource exhaustion).
   - Minimal reproduction steps or proof-of-concept using sanitized test data (never submit real production credentials, private keys, or customer PII).
   - Suggested remediation or hardening ideas, if known.

Maintainers aim to acknowledge receipt, validate reproducibility against current `main`, coordinate a fix without weakening architectural boundaries (`Blueprint -> Contract -> Application -> Module`), and publish advisory details once remediation is verified.

---

## Production Hardening Checklist

Operators deploying Veronica in staged or multi-tenant environments should verify the following fail-closed controls:

1. **Strong Cryptographic Identity**:
   - Enable Ed25519 (`serve-asgi --ed25519-pubkeys-file`) or HMAC-SHA256 authentication (`--require-hmac`) together with an explicit RBAC policy (`--rbac-policy-file` / `VERONICA_RBAC_POLICY_FILE`).
   - Never use all-zero placeholder keys or symlinked keyring files (rejected fail-closed at startup). Rotate keys via the documented 3-phase rolling procedure ([docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)).
2. **Durable Anti-Replay Protection**:
   - In multi-replica PostgreSQL deployments (`VERONICA_AGENT_POSTGRES_DSN`), keep `veronica_replay_nonces` WAL-logged (`LOGGED`, the default). Any legacy `UNLOGGED` table is rejected fail-closed at signed startup and `/ready` unless explicitly opted out (`VERONICA_POSTGRES_NONCE_UNLOGGED=1`).
3. **External LLM & Module Isolation**:
   - Set `VERONICA_REQUIRE_EXTERNAL_LLM=1` alongside `VERONICA_LLM_BASE_URL` and `VERONICA_LLM_API_KEY` so production processes refuse to fall back to the local Stub adapter.
   - Set `VERONICA_MODULE_EXECUTION_ISOLATION=subprocess` when process-level isolation is desired for modules, and configure an explicit `VERONICA_WORKSPACE_SEARCH_ROOT` jail when enabling `workspace_search_module`.
4. **Least-Privilege Containers & Kubernetes**:
   - Run with non-root UID, `read_only` root filesystem, dropped Linux capabilities (`ALL`), `no-new-privileges`, `seccomp` runtime default, and Kubernetes `NetworkPolicy` + out-of-band `Secret` injection (`deploy/k8s/`).
5. **Offline Evidence & Dependency Verification**:
   - Periodically verify dependency lock baselines, container/Kubernetes contracts, and exported audit snapshots offline via `veronica.cli` and the independent Go Witness ([docs/VERIFICATION.md](docs/VERIFICATION.md)).
