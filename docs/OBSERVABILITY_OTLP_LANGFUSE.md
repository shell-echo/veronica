# Veronica Zero-Dependency OTLP Trace Collection & Langfuse Integration Guide

**Scope & Honesty Boundary**: This observability pipeline is an internal application-layer prototype (`application_internal_prototype`). It is strictly **non-authoritative** and **fail-open** for governed business execution, while enforcing **fail-closed** authorization for external telemetry export. It does **not** substitute for BP01/BP02/BP03 tamper-evident audit snapshots, offline witness verification, technical-usage accounting, or BP03R2 deletion completion proofs.

## Architecture Overview

Veronica collects structured execution spans using pure Python 3.14+ standard library code with zero external packages:

- **Internal Tracing Core (`src/veronica/telemetry/`)**:
  - `model.py`: Deep-immutable `TelemetrySpan`, `TraceHandle`, `SpanEvent`, `SpanLink`, closed vocabularies, and static `ANCHOR_REGISTRY` mapping logical stages to Python symbols.
  - `context.py`: Frame-scoped `ContextVar` bindings plus `IsolatedStreamIterator`, giving every SSE stream its own exclusive `contextvars.Context` so same-tenant interleaved streams never cross-contaminate traces, pinned routes, or execution receipts.
  - `policy.py`: `TelemetryExportAuthorizer` port (binding `ExportEligibilityDecision`, `DataHandlingDecision`, and BP03 final authorization), closed-domain `prod_zero_pii` projection, and bounded fail-closed `dev_whitebox` redaction. `reasoning_content` and `thinking_delta` are forbidden in all profiles.
  - `ports.py`, `pipeline.py`, `observers.py`: Non-blocking `TelemetrySinkPort` abstraction, deterministic root sampling, atomic per-run span budgets with root reservation, and observer bridging (`compose_telemetry_observer` runs `inner_observer` outside telemetry's own `try/except`, preserving existing caller observer semantics such as `_emit_observer`).
- **Governed OTLP Adapter (`src/veronica/adapters/`)**:
  - `otlp_codec.py`: OTLP/HTTP JSON v1 wire encoder (`resourceSpans -> scopeSpans -> spans`, `uint64` nanosecond strings, `bool`-before-`int` `AnyValue`, `partialSuccess.rejectedSpans` parsing).
  - `langfuse_projection.py`: Explicit `StandardOtlpProjection`, `LangfuseV3Projection`, and `LangfuseV4Projection` (configured explicitly via `VERONICA_OTLP_PROJECTION`; never guessed from URL substrings). `langfuse_v4` automatically attaches `x-langfuse-ingestion-version: 4` for native v4 observations-first ingestion, while `langfuse_v3` remains supported for backward compatibility.
  - `otlp_http_sink.py`: Async drop-newest byte- and tenant-bounded exporter built over `PinnedEgressHttpClient`, with drain-interruptible bounded DNS resolution, post-DNS/pre-dial authorization revalidation, `CLOSED -> OPEN -> HALF_OPEN` circuit breaker, and deadlock-free `RuntimeLifecycleManager` drain integration.

## Captured Internal Spans

Each traced session turn produces a nested causal trace tree:

- `veronica.agent.run` (root)
  - `veronica.ingress.route_and_policy` (surface, tool count, sandbox/planner flags, failover targets)
  - `veronica.context.compaction` (L1/L2/L3 tier, mode, trigger, tokens before/after, emergency overflow flag)
  - `veronica.budget.fence` (requested vs effective `max_tokens`, constraint sources, runtime clamp warning)
  - `veronica.llm.generation` (per-attempt provider/model, failover flag, skipped open circuits, client-observable TTFE, latency, token usage, finish reason, structured output validation status)
  - `veronica.tool.exec` (exact per-tool duration across serial and parallel execution, parenting nested vision and subagent calls)
  - `veronica.tool.projection` (same-unit UTF-8 byte delta, `result_ref` presence, destructive truncation flag)
  - `veronica.loop.guard`, `veronica.llm.tool_call_recovery`, `veronica.loop.fallback_summary`

## Export Profiles & Authorization

Export is **disabled by default** (`VERONICA_OTLP_EXPORT_ENABLED=false`).

| Profile | Intended Use | Data Exported | Authorization Requirement |
| :--- | :--- | :--- | :--- |
| `prod_zero_pii` (default) | Staging / controlled telemetry | Closed-enum stage names, timings, numeric token/byte counts, closed error codes, catalog-allowlisted model names, logical code anchors. No prompts, outputs, raw IDs, or `reasoning_content`. | Requires explicit BP03R2 `TelemetryExportAuthorizer` (or explicit synthetic/prototype local opt-in). |
| `dev_whitebox` | Local debugging only | Adds bounded, redacted diagnostic summaries (`<= 1024` UTF-8 bytes) and session/run correlation IDs. Still forbids secrets and `reasoning_content`. | Refuses public internet endpoints by default; requires local/approved private destination and explicit opt-in. |

> **Expected behavior before starting Quick Start**: `PrototypeDeploymentExportAuthorizer` enforces **both** a synthetic/prototype source prefix (`proto:`, `dev:`, `test:`) **and** a private/loopback destination. Ordinary `runtime:` tenant requests sent to the `multitenant` container remain fail-closed (zero exported bytes) until an authoritative BP03R2 `TelemetryExportAuthorizer` is injected. To emit and verify a live synthetic trace end-to-end against the local Compose stack, use the live qualification gate command below.

## Quick Start with Optional Self-Hosted Langfuse v4 Overlay

Start Veronica together with the isolated self-hosted Langfuse v4 stack (`4.107.0` + ClickHouse `26.3.87.14`; only Langfuse Web publishes on `127.0.0.1:3000`; Postgres, ClickHouse, Redis, and MinIO stay on an internal Docker network):

```sh
export VERONICA_INTERSERVICE_SECRET="<generate-random-secret>"
export LANGFUSE_NEXTAUTH_SECRET="<generate-random-secret>"
export LANGFUSE_SALT="<generate-random-secret>"
export LANGFUSE_ENCRYPTION_KEY="<generate-64-hex-chars>"
export LANGFUSE_POSTGRES_PASSWORD="<generate-random-password>"
export LANGFUSE_CLICKHOUSE_PASSWORD="<generate-random-password>"
export LANGFUSE_REDIS_PASSWORD="<generate-random-password>"
export LANGFUSE_MINIO_ROOT_USER="langfuse-minio"
export LANGFUSE_MINIO_ROOT_PASSWORD="<generate-random-password>"

docker compose -f deploy/compose/multitenant.yaml \
               -f deploy/compose/observability.langfuse.yaml up -d --build
```

Create a project in `http://127.0.0.1:3000` (running pinned Langfuse `4.107.0`), copy its Public/Secret API keys, and then recreate the `multitenant` container so it receives the new environment variables (the overlay defaults `VERONICA_OTLP_EXPORT_ENABLED=false`, `VERONICA_OTLP_PROJECTION=langfuse_v4` — which automatically attaches `x-langfuse-ingestion-version: 4` while leaving `VERONICA_LANGFUSE_INGESTION_VERSION` unset so switching to `langfuse_v3` omits the header by default — and scopes `VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS` strictly to the dedicated `172.30.240.0/24` Compose bridge subnet):

```sh
export VERONICA_OTLP_EXPORT_ENABLED="true"
export VERONICA_OTLP_PROJECTION="langfuse_v4"
export VERONICA_OTLP_PROFILE="dev_whitebox"
export VERONICA_OTLP_ALLOWED_PRIVATE_CIDRS="172.30.240.0/24"
export VERONICA_OTLP_PROTOTYPE_LOCAL_OPT_IN="true"
export VERONICA_LANGFUSE_PUBLIC_KEY="pk-lf-..."
export VERONICA_LANGFUSE_SECRET_KEY="sk-lf-..."

docker compose -f deploy/compose/multitenant.yaml \
               -f deploy/compose/observability.langfuse.yaml up -d --force-recreate multitenant
```

To verify live synthetic ingestion + Public API readback directly against the running Langfuse `4.107.0` instance:

```sh
VERONICA_TEST_LANGFUSE_URL="http://127.0.0.1:3000" \
VERONICA_TEST_LANGFUSE_PUBLIC_KEY="pk-lf-..." \
VERONICA_TEST_LANGFUSE_SECRET_KEY="sk-lf-..." \
PYTHONPATH=src:spec/contract/source_inputs python3.14 -B -m unittest -v tests/integration/test_langfuse_live_smoke.py
```

## Switching to Any Other OTLP Backend (Zero Code Changes)

Because Veronica speaks standard OTLP/HTTP JSON, switching to Arize Phoenix, Jaeger, Grafana Tempo, or an OpenTelemetry Collector only requires updating environment variables (`VERONICA_LANGFUSE_*` credentials and ingestion version headers are never inherited when `VERONICA_OTLP_PROJECTION=standard`):

```sh
export VERONICA_OTLP_EXPORT_ENABLED="true"
export VERONICA_OTLP_ENDPOINT="http://127.0.0.1:4318/v1/traces"
export VERONICA_OTLP_PROJECTION="standard"
export VERONICA_OTLP_ALLOW_INSECURE_LOCAL_HTTP="true"
export VERONICA_OTLP_ALLOW_LOOPBACK="true"
```

## Live Compatibility Qualification Gate

Offline mock OTLP tests verify internal tracing, wire schema conformance, privacy boundaries, egress security, and lifecycle safety. Full Langfuse v4 compatibility requires running `tests/integration/test_langfuse_live_smoke.py` against a pinned Langfuse v4 instance (`VERONICA_TEST_LANGFUSE_URL`, `VERONICA_TEST_LANGFUSE_PUBLIC_KEY`, `VERONICA_TEST_LANGFUSE_SECRET_KEY`) to verify both native v4 OTLP ingestion (`x-langfuse-ingestion-version: 4`) and Public API v2 readback. Legacy Langfuse v3 deployments can continue setting `VERONICA_OTLP_PROJECTION="langfuse_v3"` (which omits `x-langfuse-ingestion-version` unless explicitly overridden via `VERONICA_LANGFUSE_INGESTION_VERSION`).
