<p align="right"><a href="OBSERVABILITY_OTLP_LANGFUSE.md"><strong>English</strong></a> · <a href="OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md">简体中文</a></p>

# Veronica Zero-Dependency OTLP Tracing & Langfuse Integration Guide

> **Scope & Honesty Boundary**: This pipeline is an internal application-layer prototype (`application_internal_prototype`, tracked as `CAP-13` `partial` in [PLATFORM_EXTENSION_FOUNDATION.md](PLATFORM_EXTENSION_FOUNDATION.md)). It is **non-authoritative**, **best-effort** (bounded drop-newest backpressure), **fail-open** for user business execution, and **fail-closed** for external export authorization. It never replaces tamper-evident audit snapshots, offline Witness verification, or budget accounting.

---

## 1. Architecture Overview (Zero External Dependencies)

Veronica collects and exports OpenTelemetry (OTLP/HTTP JSON) traces using pure Python 3.14+ standard libraries:

| Component | Files | What It Does |
| :--- | :--- | :--- |
| **Trace Data Model** | `src/veronica/telemetry/model.py` | Immutable `TelemetrySpan`, `TraceHandle`, closed stage/error vocabularies, and static code-anchor registry. |
| **Stream Context Isolation** | `src/veronica/telemetry/context.py` | Gives every concurrent SSE stream its own isolated `contextvars.Context` (`IsolatedStreamIterator`) so interleaved requests never cross-contaminate traces. |
| **Privacy & Export Policy** | `src/veronica/telemetry/policy.py` | Enforces `TelemetryExportAuthorizer` (with non-blocking timeouts), zero-PII `prod_zero_pii`, and redacted `dev_whitebox` (stripping URL credentials, query strings, and secrets). `reasoning_content` is forbidden in all profiles. |
| **Sampling & Pipeline** | `src/veronica/telemetry/{ports,pipeline,observers}.py` | Deterministic root sampling, per-run span caps, multi-sink fan-out, and exception-isolated observer bridging. |
| **OTLP Wire Codec** | `src/veronica/adapters/otlp_codec.py` | Encodes OTLP/HTTP JSON v1 payloads (`resourceSpans -> scopeSpans -> spans`) with strict numeric/boolean encoding. |
| **Langfuse & Standard Projectors** | `src/veronica/adapters/langfuse_projection.py` | Explicit `VERONICA_OTLP_PROJECTION`: `standard`, `langfuse_v3`, or `langfuse_v4` (automatically sends `x-langfuse-ingestion-version: 4` for native v4 observations-first ingestion). |
| **Async HTTP Exporter** | `src/veronica/adapters/otlp_http_sink.py` | Drop-newest byte/tenant-bounded sender over `PinnedEgressHttpClient` with strict public vs. private-CIDR egress rules, pre-write auth re-checks, circuit breaker, and graceful shutdown draining. |

---

## 2. Trace Tree & Captured Spans

Every traced turn (sync, SSE, direct turn, tool loop, or OpenAI Chat/Responses gateway) emits a causal span tree:

```text
veronica.agent.run
├── veronica.ingress.route_and_policy
├── veronica.context.compaction
├── veronica.budget.fence
├── veronica.llm.generation
├── veronica.tool.exec
│   ├── veronica.vision.review        (optional multimodal draft critique)
│   └── veronica.delegation.run       (optional subagent delegation)
│       ├── veronica.llm.generation
│       └── veronica.tool.exec
├── veronica.tool.projection          (emitted on payload slimming/truncation)
└── veronica.completion.gate / veronica.plan.updated / veronica.loop.guard
```

| Span | Key Recorded Signals |
| :--- | :--- |
| `veronica.agent.run` | Normalized `task_outcome`, total tokens (on session/sync entrypoints), and main-loop prompt-cache trio (`main_loop_prompt_tokens`, `cached_prompt_tokens`, `cache_hit_ratio`). |
| `veronica.ingress.route_and_policy` | Surface, exposed/deferred tool counts, sandbox/planner/external-MCP/memory flags, injected memory count, and failover candidate count. |
| `veronica.context.compaction` | Compaction tier (L1/L2/L3), mode, trigger, tokens before/after, and emergency overflow flag. |
| `veronica.budget.fence` | Requested vs. effective `max_tokens`, constraint sources, and runtime clamp warnings. |
| `veronica.llm.generation` | Provider/model, wire protocol (`openai_chat`/`openai_responses`/`anthropic_messages`/`gemini_generate`), failover & skipped open circuits, TTFE, latency, `gen_ai.usage.input_tokens`, cache-read tokens, mutually exclusive Langfuse `usage_details` (`input` vs `input_cache_read`), and finish reason. |
| `veronica.tool.exec` | Exact serial/parallel duration (`parallel_batch_size`), tool source (`builtin` \| `external_mcp` \| `module`), deterministic verifier status (`sandbox_verify_artifact`), and redacted MCP server/tool names (`dev_whitebox` only). |
| `veronica.delegation.run` | Delegation mode (`isolated` \| `snapshot` \| `explorer` \| `reviewer`), step/tool counts, total tokens, and child spans (`is_subagent_tool=true`). |
| `veronica.tool.projection` | Byte counts (`raw`, `slimmed`, `projected`), `result_ref` presence, truncation flag, or post-execution serialization errors. |
| `veronica.completion.gate` & guards | Unmet completion reasons (`nudge`/`final`), plan updates, bounded orphan claim counts (`claim_reconciliation`), loop-guard reasons, tool-call recovery, and fallback summaries. |

---

## 3. Export Profiles & Authorization

Export is **disabled by default** (`VERONICA_OTLP_EXPORT_ENABLED=false`).

| Profile | Best For | What Leaves Veronica | Authorization Rule |
| :--- | :--- | :--- | :--- |
| `prod_zero_pii` (default) | Staging / controlled production | Closed stage names, timings, numeric counts, error codes, and allowlisted model/provider names (`VERONICA_OTLP_KNOWN_SAFE_*`). **Zero prompts, outputs, raw IDs, or `reasoning_content`.** | Requires an authoritative `TelemetryExportAuthorizer` (or explicit local synthetic prototype opt-in). |
| `dev_whitebox` | Local / approved private debugging | Adds bounded, redacted diagnostic summaries (`<= 1024` bytes) and session/run IDs. Strips URL credentials/query params; forbids secrets and `reasoning_content`. | Refuses public internet endpoints unless authorized **and** `VERONICA_OTLP_ALLOW_REMOTE_DEV_WHITEBOX=true`. |

> **Production Safety Rule**: `PrototypeDeploymentExportAuthorizer` allows only synthetic prefixes (`proto:`, `dev:`, `test:`) sent to local/private destinations. Real `runtime:` traffic stays **fail-closed** (`DenyAllExportAuthorizer`, zero bytes exported) until your deployment injects an authoritative `TelemetryExportAuthorizer` into `MultiTenantPlatformRuntime(..., telemetry_authorizer=...)`. Never disguise `runtime:` traffic with synthetic prefixes.

---

## 4. Setup Options

### Option A: Self-Hosted Local Langfuse v4 (Docker Compose)

Runs isolated Langfuse v4 (`4.107.0`) + ClickHouse (`26.3.87.14`) alongside Veronica. Only Langfuse Web binds to `127.0.0.1:3000`; Postgres, ClickHouse, Redis, and MinIO stay internal-only. (Use URL-safe alphanumeric characters for `LANGFUSE_POSTGRES_PASSWORD`.)

```sh
export VERONICA_INTERSERVICE_SECRET="<generate-random-secret>"
export LANGFUSE_NEXTAUTH_SECRET="<generate-random-secret>"
export LANGFUSE_SALT="<generate-random-secret>"
export LANGFUSE_ENCRYPTION_KEY="<generate-64-hex-chars>"
export LANGFUSE_POSTGRES_PASSWORD="<generate-url-safe-password>"
export LANGFUSE_CLICKHOUSE_PASSWORD="<generate-random-password>"
export LANGFUSE_REDIS_PASSWORD="<generate-random-password>"
export LANGFUSE_MINIO_ROOT_USER="langfuse-minio"
export LANGFUSE_MINIO_ROOT_PASSWORD="<generate-random-password>"

docker compose -f deploy/compose/multitenant.yaml \
               -f deploy/compose/observability.langfuse.yaml up -d --build
```

Create a project at `http://127.0.0.1:3000`, copy its Public/Secret keys, and recreate `multitenant` (`VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS` inherits `${LANGFUSE_EGRESS_SUBNET:-172.30.240.0/24}` automatically):

```sh
export VERONICA_OTLP_EXPORT_ENABLED="true"
export VERONICA_OTLP_PROJECTION="langfuse_v4"
export VERONICA_OTLP_PROFILE="dev_whitebox"
export VERONICA_OTLP_PROTOTYPE_LOCAL_OPT_IN="true"
export VERONICA_OTLP_KNOWN_SAFE_MODELS="veronica-stub-v1"
export VERONICA_OTLP_KNOWN_SAFE_PROVIDERS="stub"
export VERONICA_LANGFUSE_PUBLIC_KEY="pk-lf-..."
export VERONICA_LANGFUSE_SECRET_KEY="sk-lf-..."

docker compose -f deploy/compose/multitenant.yaml \
               -f deploy/compose/observability.langfuse.yaml up -d --force-recreate multitenant
```

> **Langfuse v4 API Note**: Fresh Langfuse v4 runs in `events_only` mode (legacy `/api/public/traces/{id}` returns `404`). Read back spans via `GET /api/public/v2/observations?traceId=<trace_id>&fields=core,basic,time,io,metadata,model,usage`.

### Option B: External Langfuse (Cloud or Remote Self-Hosted)

No local Langfuse container is needed. Point Veronica to EU Cloud (`https://cloud.langfuse.com/api/public/otel/v1/traces`), US Cloud (`https://us.cloud.langfuse.com/api/public/otel/v1/traces`), or your remote HTTPS Langfuse instance using the backend-free overlay `deploy/compose/observability.otlp.yaml`:

```sh
export VERONICA_OTLP_EXPORT_ENABLED="true"
export VERONICA_OTLP_ENDPOINT="https://cloud.langfuse.com/api/public/otel/v1/traces"
export VERONICA_OTLP_PROJECTION="langfuse_v4"         # use "langfuse_v3" for legacy v3
export VERONICA_OTLP_PROFILE="prod_zero_pii"          # recommended for external SaaS
export VERONICA_OTLP_KNOWN_SAFE_MODELS="gpt-4.1-mini,deepseek-chat"
export VERONICA_OTLP_KNOWN_SAFE_PROVIDERS="openai_compat,anthropic"
export VERONICA_LANGFUSE_PUBLIC_KEY="pk-lf-..."
export VERONICA_LANGFUSE_SECRET_KEY="sk-lf-..."

docker compose -f deploy/compose/multitenant.yaml \
               -f deploy/compose/observability.otlp.yaml up -d --build
```

**External Egress & Credential Rules**:
- **Authorization**: Ordinary `runtime:` traffic still requires an injected `TelemetryExportAuthorizer`.
- **Public vs. Private VPC**: Public HTTPS accepts strictly globally-routable IPs (blocking RFC 1918, loopback, link-local, IMDS, and CGNAT). Private VPC targets must set `VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS="<vpc-subnet>"` and present a CA-trusted TLS cert.
- **Credential Precedence**: Setting either `VERONICA_OTLP_BASIC_USER` or `_PASSWORD` uses only that pair (never mixed with `VERONICA_LANGFUSE_*`). Langfuse keys apply only when `VERONICA_OTLP_PROJECTION` is `langfuse_v4` or `langfuse_v3`.

### Option C: Standard OTLP Backend (Phoenix, Jaeger, Tempo, OTel Collector)

```sh
export VERONICA_OTLP_EXPORT_ENABLED="true"
export VERONICA_OTLP_ENDPOINT="http://127.0.0.1:4318/v1/traces"
export VERONICA_OTLP_PROJECTION="standard"
export VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP="true"
export VERONICA_OTLP_ALLOW_LOOPBACK="true"
```

---

## 5. Key Environment Variables & Prometheus Metrics

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `VERONICA_OTLP_EXPORT_ENABLED` | `false` | Master switch for OTLP initialization |
| `VERONICA_OTLP_ENDPOINT` | `""` | Exact OTLP/HTTP traces URL (misconfiguration fails open and sets `veronica_telemetry_config_valid=0`) |
| `VERONICA_OTLP_PROJECTION` | `standard` | Dialect: `standard`, `langfuse_v3`, or `langfuse_v4` |
| `VERONICA_OTLP_PROFILE` | `prod_zero_pii` | `prod_zero_pii` (closed domain) or `dev_whitebox` (bounded redacted summaries) |
| `VERONICA_LANGFUSE_INGESTION_VERSION` | `""` | Auto-defaults to `4` for `langfuse_v4`; optional `3` for `langfuse_v3`; ignored for `standard` |
| `VERONICA_OTLP_KNOWN_SAFE_MODELS` / `_PROVIDERS` / `_OFFERINGS` | `""` | Comma-separated allowlist for `prod_zero_pii` (unlisted values become `unregistered_*`) |
| `VERONICA_OTLP_ALLOW_PUBLIC_HTTPS` | auto (`true` if `https` & no CIDRs) | Allows globally-routable public HTTPS targets |
| `VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS` | `""` | Comma-separated private/loopback CIDRs allowed for local or VPC endpoints |
| `VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP` | `false` | Allows plaintext HTTP strictly inside allowlisted private/loopback CIDRs |
| `VERONICA_OTLP_ALLOW_REMOTE_DEV_WHITEBOX` | `false` | Explicit opt-in required to combine `dev_whitebox` with non-private endpoints |

**Zero-PII Diagnostics (`GET /metrics?format=prometheus`)**:
- **Config & Auth**: `veronica_telemetry_enabled`, `veronica_telemetry_config_valid`, `veronica_telemetry_authorizer_configured`, `veronica_telemetry_config_errors_total`
- **Export & Errors**: `veronica_telemetry_spans_exported_total`, `veronica_telemetry_spans_dropped_total`, `veronica_telemetry_export_failures_total`, `veronica_telemetry_export_auth_errors_total`, `veronica_telemetry_export_timeouts_total`, `veronica_telemetry_export_rejected_4xx_total`, `veronica_telemetry_partial_rejected_total`
- **Policy & Backpressure**: `veronica_telemetry_auth_denied_total`, `veronica_telemetry_dropped_auth_revoked_total`, `veronica_telemetry_dropped_queue_full_total`, `veronica_telemetry_dropped_tenant_quota_total`, `veronica_telemetry_dropped_shutdown_total`, `veronica_telemetry_dropped_circuit_open_total`, `veronica_telemetry_queue_bytes`, `veronica_telemetry_circuit_open`

---

## 6. Runnable Demo & Live Compatibility Gate

Run the zero-dependency offline demo (uses an in-process loopback collector to verify default denial, Langfuse v4 hierarchy, and redaction):

```sh
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_otlp_langfuse_demo.py
```

Run the live Langfuse v4 readback gate against a running Langfuse `4.107.0` instance (for private VPC HTTPS, also set `VERONICA_TEST_LANGFUSE_ALLOWED_PRIVATE_CIDRS`):

```sh
VERONICA_TEST_LANGFUSE_URL="http://127.0.0.1:3000" \
VERONICA_TEST_LANGFUSE_PUBLIC_KEY="pk-lf-..." \
VERONICA_TEST_LANGFUSE_SECRET_KEY="sk-lf-..." \
PYTHONPATH=src:spec/contract/source_inputs python3.14 -B -m unittest -v tests/integration/test_langfuse_live_smoke.py
```
