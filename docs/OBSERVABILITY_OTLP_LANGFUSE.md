<p align="right"><a href="OBSERVABILITY_OTLP_LANGFUSE.md"><strong>English</strong></a> · <a href="OBSERVABILITY_OTLP_LANGFUSE.zh-CN.md">简体中文</a></p>

# Veronica Zero-Dependency OTLP Trace Collection & Langfuse Integration Guide

**Scope & Honesty Boundary**: This observability pipeline is an internal application-layer prototype (`application_internal_prototype`, tracked in the [Platform Extension Foundation](PLATFORM_EXTENSION_FOUNDATION.md) with status `partial`). It is strictly **non-authoritative**, **best-effort** (no batch retry queue; bounded drop-newest backpressure), and **fail-open** for governed business execution, while enforcing **fail-closed** authorization for external telemetry export. It does **not** substitute for WorkOrder, governed module, or Agent tamper-evident audit snapshots, offline witness verification, technical-usage accounting, or verified session-erasure completion proofs.

## Architecture Overview

Veronica collects structured execution spans using pure Python 3.14+ standard library code with zero external packages:

- **Internal Tracing Core (`src/veronica/telemetry/`)**:
  - `model.py`: Deep-immutable `TelemetrySpan`, `TraceHandle`, `SpanEvent`, `SpanLink`, closed vocabularies (including sync and streaming surfaces), and static `ANCHOR_REGISTRY` mapping logical stages to Python symbols.
  - `context.py`: Frame-scoped `ContextVar` bindings plus `IsolatedStreamIterator`, giving every SSE stream its own exclusive `contextvars.Context` so same-tenant interleaved streams never cross-contaminate traces, pinned routes, or execution receipts.
  - `policy.py`: `TelemetryExportAuthorizer` port (binding `ExportEligibilityDecision`, `DataHandlingDecision`, and final operation authorization with bounded non-blocking timeout enforcement), closed-domain `prod_zero_pii` projection, and bounded fail-closed `dev_whitebox` redaction (stripping URL userinfo, all URL query/fragment strings, and obfuscated secrets). `reasoning_content` and `thinking_delta` are strictly forbidden in all profiles.
  - `ports.py`, `pipeline.py`, `observers.py`: Non-blocking `TelemetrySinkPort` abstraction, tenant-identity-preserving `CompositeTelemetrySink`, deterministic root sampling, atomic per-run span budgets with root reservation, and observer bridging (`compose_telemetry_observer` runs `inner_observer` outside telemetry's own `try/except`, preserving existing caller observer semantics).
- **Governed OTLP Adapter (`src/veronica/adapters/`)**:
  - `otlp_codec.py`: OTLP/HTTP JSON v1 wire encoder (`resourceSpans -> scopeSpans -> spans`, `uint64` nanosecond strings, `bool`-before-`int` `AnyValue`, strict ASCII `int64` `partialSuccess.rejectedSpans` parsing).
  - `langfuse_projection.py`: Explicit `StandardOtlpProjection`, `LangfuseV3Projection`, and `LangfuseV4Projection` (configured explicitly via `VERONICA_OTLP_PROJECTION`; never guessed from URL substrings). `langfuse_v4` automatically attaches `x-langfuse-ingestion-version: 4` for native v4 observations-first ingestion, while `langfuse_v3` remains supported for backward compatibility.
  - `otlp_http_sink.py`: Async drop-newest byte- and tenant-bounded exporter built over `PinnedEgressHttpClient`, enforcing strict globally-routable vs explicit private-CIDR egress classification, bounded drain-interruptible DNS/TCP/TLS handling, multi-IP failover across validated DNS targets, post-TLS/pre-write authorization revalidation before a single HTTP byte is written, `CLOSED -> OPEN -> HALF_OPEN` circuit breaker, and deadlock-free `RuntimeLifecycleManager` drain integration.

## Captured Internal Spans

Each traced execution turn (across sync sessions, SSE sessions, direct turns, tool loops, and OpenAI Chat/Responses sync & SSE gateways) produces a nested causal trace tree:

- `veronica.agent.run` (root — records normalized `veronica.harvest.task_outcome` across all surfaces, `veronica.harvest.total_tokens` on session and synchronous entrypoints, plus the atomic main-loop prompt-cache trio `veronica.harvest.main_loop_prompt_tokens`, `veronica.harvest.cached_prompt_tokens`, and `veronica.harvest.cache_hit_ratio` whenever a session turn completes with `prompt_tokens > 0`; OpenAI Chat/Responses SSE streams record per-attempt token usage on `veronica.llm.generation`)
  - `veronica.ingress.route_and_policy` (surface, exposed/deferred tool counts, sandbox/planner/external-MCP/memory flags, external MCP discovery & error counts even when no tools are active, post-filter injected memory count, recovery-receipt injection flag, and failover targets)
  - `veronica.context.compaction` (L1/L2/L3 tier, mode, trigger, tokens before/after, emergency overflow flag)
  - `veronica.budget.fence` (requested vs effective `max_tokens`, constraint sources, runtime clamp warning)
  - `veronica.llm.generation` (per-attempt provider/model, wire protocol including `openai_chat`/`openai_responses`/`anthropic_messages`/`gemini_generate`, failover flag, skipped open circuits, client-observable TTFE, latency, inclusive `gen_ai.usage.input_tokens`, `gen_ai.usage.cache_read.input_tokens` when cache reads occur, mutually exclusive Langfuse `usage_details` splitting `input` vs `input_cache_read`, finish reason, and structured output validation status; Anthropic `cache_creation_input_tokens` currently remains folded into uncached `input` in non-authoritative telemetry)
  - `veronica.tool.exec` (exact per-tool duration across serial and parallel read-only batches with `veronica.parallel_batch_size`, runtime-bound `veronica.tool.source` (`builtin` | `external_mcp` | `module`), deterministic verifier status/defect counts for `sandbox_verify_artifact`, and parenting nested `veronica.vision.review` (`veronica.vision.is_draft` for reviews entering `_execute_vision_review`) and `veronica.delegation.run` calls; in `dev_whitebox` only, redacted `veronica.mcp.server_id` / `veronica.mcp.remote_tool_name` are attached for external MCP calls)
  - `veronica.delegation.run` (closed `veronica.delegation.mode` (`isolated` | `snapshot` | `explorer` | `reviewer`), `steps_used`, `tools_attempted_count`, `tools_completed_count`, and `total_tokens`, parenting nested child `veronica.llm.generation` and read-only `veronica.tool.exec` spans marked `veronica.delegation.is_subagent_tool=true`)
  - `veronica.tool.projection` (emitted when payload reduction or source truncation occurs — including `raw_utf8_bytes`, `slimmed_utf8_bytes`, `projected_utf8_bytes`, `result_ref` presence, and destructive truncation — or on strict post-execution serialization errors when `veronica.tool.exec` had succeeded)
  - `veronica.completion.gate` (mid-loop `phase=nudge` and terminal `phase=final` closed-domain `unmet_reasons`), `veronica.plan.updated`, `veronica.tool.claim_reconciliation` (bounded `orphan_count`, never exporting raw `call_id`), `veronica.loop.guard` (dedicated closed `veronica.guard.reason` taxonomy), `veronica.llm.tool_call_recovery`, `veronica.loop.fallback_summary`

## Export Profiles & Authorization

Export is **disabled by default** (`VERONICA_OTLP_EXPORT_ENABLED=false`).

| Profile | Intended Use | Data Exported | Authorization Requirement |
| :--- | :--- | :--- | :--- |
| `prod_zero_pii` (default) | Staging / controlled telemetry | Closed-enum stage names, timings, numeric token/byte counts, closed error codes, catalog-allowlisted model/provider/offering names (`VERONICA_OTLP_KNOWN_SAFE_*`), logical code anchors. No prompts, outputs, raw IDs, or `reasoning_content`. | Requires an authoritative export-governance `TelemetryExportAuthorizer` (or explicit synthetic/prototype local opt-in). |
| `dev_whitebox` | Local / approved private debugging | Adds bounded, redacted diagnostic summaries (`<= 1024` UTF-8 bytes) and session/run correlation IDs when diagnostic attributes are emitted. Strips URL userinfo and all URL query/fragment parameters; forbids secrets and `reasoning_content`. | Refuses public internet endpoints by default; requires local/approved private destination (or explicit `VERONICA_OTLP_ALLOW_REMOTE_DEV_WHITEBOX=true` + authorizer approval). |

> **Important Production Boundary**: `PrototypeDeploymentExportAuthorizer` enforces **both** a synthetic/prototype source prefix (`proto:`, `dev:`, `test:`) **and** a local/private destination. Ordinary `runtime:` business traffic stays **fail-closed** (`DenyAllExportAuthorizer`, zero exported bytes) until an authoritative export-governance `TelemetryExportAuthorizer` is injected via `MultiTenantPlatformRuntime(..., telemetry_authorizer=...)` or `build_telemetry_pipeline_from_env(..., authorizer=...)` with per-run governance references. Never disguise ordinary `runtime:` traffic as synthetic prefixes.

## Option A: Self-Hosted Local Langfuse v4 Overlay (Docker Compose)

Start Veronica together with the isolated self-hosted Langfuse v4 stack (`4.107.0` + ClickHouse `26.3.87.14`; only Langfuse Web publishes on `127.0.0.1:3000`; Postgres, ClickHouse, Redis, and MinIO stay on an internal Docker network with zero host ports). Use URL-safe alphanumeric characters for `LANGFUSE_POSTGRES_PASSWORD` because Compose embeds it in `DATABASE_URL`:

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

Create a project in `http://127.0.0.1:3000` (pinned Langfuse `4.107.0`), copy its Public/Secret API keys, and recreate `multitenant` with your environment settings (`VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS` automatically inherits `${LANGFUSE_EGRESS_SUBNET:-172.30.240.0/24}` so customizing the Docker bridge subnet stays in sync):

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

> **Langfuse v4 API Note**: Fresh Langfuse v4 instances run in `events_only` observations-first mode where legacy `/api/public/traces/{id}` returns HTTP `404`. Query ingested spans via `GET /api/public/v2/observations?traceId=<trace_id>&fields=core,basic,time,io,metadata,model,usage`.

## Option B: Connecting to an External Langfuse Service (Cloud or Remote Self-Hosted)

Veronica does **not** require running Langfuse locally. Because export uses standard OTLP/HTTP JSON over `PinnedEgressHttpClient` (preserving TLS SNI, certificate hostname validation, and exact Host headers), you can target:

- **Langfuse Cloud (EU)**: `https://cloud.langfuse.com/api/public/otel/v1/traces`
- **Langfuse Cloud (US)**: `https://us.cloud.langfuse.com/api/public/otel/v1/traces`
- **Remote Self-Hosted Langfuse v4/v3 (Public or Private VPC HTTPS)**: `https://langfuse.example.com/api/public/otel/v1/traces`

Use the backend-free Compose overlay `deploy/compose/observability.otlp.yaml` (no local Langfuse containers) or configure the runtime process directly:

```sh
export VERONICA_OTLP_EXPORT_ENABLED="true"
export VERONICA_OTLP_ENDPOINT="https://cloud.langfuse.com/api/public/otel/v1/traces"
export VERONICA_OTLP_PROJECTION="langfuse_v4"         # use "langfuse_v3" for legacy v3 deployments
export VERONICA_OTLP_PROFILE="prod_zero_pii"          # recommended for external SaaS
export VERONICA_OTLP_KNOWN_SAFE_MODELS="gpt-4.1-mini,deepseek-chat"
export VERONICA_OTLP_KNOWN_SAFE_PROVIDERS="openai_compat,anthropic"
export VERONICA_LANGFUSE_PUBLIC_KEY="pk-lf-..."
export VERONICA_LANGFUSE_SECRET_KEY="sk-lf-..."

docker compose -f deploy/compose/multitenant.yaml \
               -f deploy/compose/observability.otlp.yaml up -d --build
```

Key security rules for external services:

1. **Authorization Required**: Setting these environment variables configures the network/protocol transport, while ordinary `runtime:` traffic remains blocked by `DenyAllExportAuthorizer` until your deployment injects an authoritative export-governance `TelemetryExportAuthorizer` (`MultiTenantPlatformRuntime(..., telemetry_authorizer=...)`).
2. **Public vs Private VPC Egress**:
   - Public HTTPS targets (`VERONICA_OTLP_ALLOW_PUBLIC_HTTPS`, defaulting to `true` when `scheme == https` and no private CIDRs are set) accept **strictly globally-routable IPs only** (RFC 1918, loopback, link-local, IMDS, CGNAT `100.64.0.0/10`, and mixed public+private DNS results are rejected fail-closed).
   - Private VPC HTTPS targets must set `VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS="<vpc-subnet>"` (which defaults `VERONICA_OTLP_ALLOW_PUBLIC_HTTPS=false`) and present a certificate trusted by the runtime's CA store.
3. **Credential Precedence**: Basic Auth pairs are atomic. If either `VERONICA_OTLP_BASIC_USER` or `VERONICA_OTLP_BASIC_PASSWORD` is set, Veronica uses only that pair (failing closed if half-configured; never mixing with `VERONICA_LANGFUSE_*`). `VERONICA_LANGFUSE_PUBLIC_KEY` / `VERONICA_LANGFUSE_SECRET_KEY` are inherited **only** when `VERONICA_OTLP_PROJECTION` is `langfuse_v4` or `langfuse_v3`.
4. **Remote Whitebox Guard**: `dev_whitebox` is refused for public endpoints unless authorized **and** explicitly opted in via `VERONICA_OTLP_ALLOW_REMOTE_DEV_WHITEBOX=true`.

## Option C: Switching to Any Other OTLP Backend

Once export authorization is configured, switching to Arize Phoenix, Jaeger, Grafana Tempo, or an OpenTelemetry Collector requires only environment variable changes (`VERONICA_LANGFUSE_*` credentials and ingestion version headers are never inherited when `VERONICA_OTLP_PROJECTION=standard`):

```sh
export VERONICA_OTLP_EXPORT_ENABLED="true"
export VERONICA_OTLP_ENDPOINT="http://127.0.0.1:4318/v1/traces"
export VERONICA_OTLP_PROJECTION="standard"
export VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP="true"
export VERONICA_OTLP_ALLOW_LOOPBACK="true"
```

## Key Environment Variables & Operational Metrics

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `VERONICA_OTLP_EXPORT_ENABLED` | `false` | Master toggle for OTLP pipeline initialization |
| `VERONICA_OTLP_ENDPOINT` | `""` | Exact OTLP/HTTP traces URL (required when enabled; misconfiguration fails open at startup and sets `veronica_telemetry_config_valid=0`) |
| `VERONICA_OTLP_PROJECTION` | `standard` | Explicit dialect: `standard`, `langfuse_v3`, or `langfuse_v4` |
| `VERONICA_OTLP_PROFILE` | `prod_zero_pii` | `prod_zero_pii` (closed domain) or `dev_whitebox` (bounded redacted summaries) |
| `VERONICA_LANGFUSE_INGESTION_VERSION` | `""` | Auto-defaults to `4` for `langfuse_v4`; omitted for `langfuse_v3` unless set to `3`; ignored from env when `VERONICA_OTLP_PROJECTION=standard` (and rejected if passed non-empty directly to `OtlpHttpSinkConfig(projection='standard', ...)`) |
| `VERONICA_OTLP_KNOWN_SAFE_MODELS` / `_PROVIDERS` / `_OFFERINGS` | `""` | Comma-separated deployment-trusted catalog names permitted in `prod_zero_pii` (unlisted values project as `unregistered_*`) |
| `VERONICA_OTLP_ALLOW_PUBLIC_HTTPS` | auto (`true` if `https` & no CIDRs) | Allows globally-routable public HTTPS destinations |
| `VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS` | `""` | Comma-separated private/loopback CIDRs allowed for local or VPC endpoints |
| `VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP` | `false` | Permits plaintext HTTP strictly inside allowlisted private/loopback CIDRs |
| `VERONICA_OTLP_ALLOW_REMOTE_DEV_WHITEBOX` | `false` | Explicit opt-in required to combine `dev_whitebox` with non-private endpoints |

Zero-PII Prometheus diagnostics exposed on `GET /metrics?format=prometheus` help operators distinguish disabled, misconfigured, policy-denied, credential-rejected, and transport-failed states without leaking secrets or tenant IDs:

- **Configuration & Authorizer State**: `veronica_telemetry_enabled`, `veronica_telemetry_config_valid`, `veronica_telemetry_authorizer_configured`, `veronica_telemetry_config_errors_total`
- **Export & Failure Counters**: `veronica_telemetry_spans_exported_total`, `veronica_telemetry_spans_dropped_total`, `veronica_telemetry_export_failures_total`, `veronica_telemetry_export_auth_errors_total` (HTTP 401/403), `veronica_telemetry_export_timeouts_total`, `veronica_telemetry_export_rejected_4xx_total`, `veronica_telemetry_partial_rejected_total`
- **Policy & Backpressure Counters**: `veronica_telemetry_auth_denied_total`, `veronica_telemetry_dropped_auth_revoked_total`, `veronica_telemetry_dropped_queue_full_total`, `veronica_telemetry_dropped_tenant_quota_total`, `veronica_telemetry_dropped_shutdown_total`, `veronica_telemetry_dropped_circuit_open_total`, `veronica_telemetry_queue_bytes`, `veronica_telemetry_circuit_open`

## Runnable Demo & Live Compatibility Qualification Gate

Run the zero-dependency offline demo immediately (starts an in-process loopback collector and verifies fail-closed default authorization, Langfuse v4 trace hierarchy, and redaction boundaries):

```sh
PYTHONPATH=src:spec/contract/source_inputs python3 -B examples/governed_otlp_langfuse_demo.py
```

Run the live Langfuse v4 qualification gate against a running local or private-VPC Langfuse `4.107.0` instance (for private-VPC HTTPS, also set `VERONICA_TEST_LANGFUSE_ALLOWED_PRIVATE_CIDRS`):

```sh
VERONICA_TEST_LANGFUSE_URL="http://127.0.0.1:3000" \
VERONICA_TEST_LANGFUSE_PUBLIC_KEY="pk-lf-..." \
VERONICA_TEST_LANGFUSE_SECRET_KEY="sk-lf-..." \
PYTHONPATH=src:spec/contract/source_inputs python3.14 -B -m unittest -v tests/integration/test_langfuse_live_smoke.py
```

Offline unit and E2E suites (`tests/unit/test_telemetry_otlp.py` and `tests/integration/test_telemetry_trace_e2e.py`) run in CI across Python 3.14 and 3.15; live container ingestion readback (`test_langfuse_live_smoke.py`) and authoritative production export authorization remain explicit qualification gates keeping this observability foundation capability honestly marked `partial`.
