<p align="right"><a href="STATUS.md"><strong>English</strong></a> · <a href="STATUS.zh-CN.md">简体中文</a></p>

# Project Status

This document summarizes Veronica's verified capability baseline, test coverage scope, and planned engineering follow-ups in concise, human-readable form.

## Verified Capabilities

| Area | Status | Notes |
|---|---|---|
| Core Runtime & Multi-Tenant Isolation | Ready | Pure Python 3.14+ standard library implementation supporting tenant/principal scoping, RBAC roles, WorkOrder persistence, bounded stream backpressure (`429`), and `RUNNING -> DRAINING -> CLOSED` drain on shutdown |
| ASGI & Ed25519 Authentication | Ready | Uvicorn/ASGI hosting, multi-key Ed25519 request verification, 3-phase zero-downtime key rotation, `X-Veronica-Sig-Version: 2` canonical signing for new streaming/tree/cancel/WS routes, pure-stdlib ASGI WebSocket (`scope['type'] == 'websocket'`; locked A2/A3 wheels omit `websockets`/`wsproto`), and anti-replay protection with fail-closed startup cleanup |
| Governed Agent & Web Workbench | Ready | Model allowlists, atomic `BP03R1` pre-call budget reservations + lease/epoch fencing + post-call hard circuit breaker, `BP01`/`BP03R1` split-commit crash reconciliation, tool-call deduplication claims, cooperative run cancellation, branching tree sessions with `BP03R2` v2 full-tree erasure tombstones, tri-split `reasoning_content` isolation, and zero-CDN `/ui` SSE streaming & branch workbench |
| Enterprise Control Plane & Web Studio | Ready | Fail-closed `/v1/platform/*` APIs (`X-Veronica-Sig-Version: 2` enforced, 56 OpenAPI paths) backed by SQLite/PostgreSQL `ControlPlaneStorePort` for tenant lifecycle (`active`/`suspended` 423/`archived` 410), tenant-aware Model Provider Registry with durable multi-replica passive circuit breaker (`closed`/`open`/`half_open` + audited `/circuit/reset`), Extensible Model Role Registry (`text_chat`, `vision_understand`, `image_generation`, `judge_arbiter`, `video_generation`, `realtime_interactive` + dynamic custom roles), Model Offerings Catalog (`tier`, `cost_per_1k_tokens`, `latency_ms_p50` + live sliding-window P50/P95 telemetry closed-loop feedback) & CT42 multi-dimensional selection policies (`priority`, `lowest_cost`, `lowest_latency`, `highest_capacity`), Governed Deterministic Auto-Routing Rules (`/v1/platform/routing-rules` + `/evaluate` + `auto_route`/`task_tag` + OpenAI SDK `model="auto"` / `X-Veronica-*` headers) with fail-closed tool/modality/structured-output guardrails (env-var-only key references, IMDS/SSRF guards, keyless local Ollama/vLLM support, live `/models` health probes), dynamic RBAC with version CAS & anti-lockout, `BP03R1` budget recovery, and hash-chained audit logging; paired with decoupled Node.js 26 Active LTS + Next.js 16 + TypeScript 7 Web Studio template (`apps/web/`, `deploy/compose/studio.yaml`) featuring OIDC PKCE + pure-Node JWKS verification, live RBAC `policy_version` session eviction, Markdown/CSP-sandboxed Artifacts/Branch Tree Graph, server-side HITL tool approval gating, `/workspace` Auto-Route + `task_tag` selector, and interactive `/admin` Model Roles, Offerings, Auto-Routing Rules, Circuit Reset & Role Routing Simulator panels |
| OpenAI Gateway & MCP Host | Ready | OpenAI governed Chat Completions (sync + SSE), Responses API (`/v1/tenants/{tenant}/openai/v1/responses`, sync + SSE + ASGI WebSocket), `/v1/tenants/{tenant}/openai/v1/models`, and multi-revision MCP (`2025-11-25` through `2024-11-05`) over `HTTP` JSON-RPC and `stdio` |
| Governed Module System | Ready | Four audited pure-stdlib built-in modules covering SHA-256 admission, dependency closure, default `subprocess` isolation with process-group reaping (`killpg`), deprecation, and cascading `403` revocation |
| PostgreSQL 18 & Multi-Replica Shared State | Ready | Unified PostgreSQL backend covering the 10 Agent tables (`grants`, usage ledger, budget reservations, turn log, turn seq, sessions, session messages, session entries, run intents, tool-call claims), online WorkOrder snapshots, governed module lifecycle, `pg_advisory_lock` mutual exclusion, and WAL-logged replay nonces with eager durability verification at signed startup and `/ready` |
| Container & Kubernetes Deployment | Ready | Unified multi-target non-root read-only `Dockerfile` (`core`/`a2`/`a3`), `compose.yaml` (Option A3 default), `deploy/compose/` profiles, and hardened `deploy/k8s/` manifests verified against multi-replica failover |
| Python / Go Cross-Language Witness | Ready | Zero-dependency Go Witness (`tools/witness_go/`) covering 13 offline tamper-evident verifiers with strict canonical JSON parity (including unpaired-surrogate rejection and 4300-digit integer bounds) |
| Governance Sign-Off Archive | Archived | Formal kernel freeze sign-off packet, deployment qualification runbook, cloud observation evidence, and production approval archive indexed under [plans/README.md](plans/README.md) |

## Verification & CI Baseline

- **Dual-Version Python**: Full contract and integration suites verified on both Python 3.14 and Python 3.15 with zero mandatory third-party dependencies.
- **Isolated Runtime Stack**: Optional ASGI, Ed25519, HTTP client, and PostgreSQL 18 suites (`uvicorn`, `cryptography`, `httpx`, `asyncpg`) pass with zero skips in CI-aligned PostgreSQL validation.
- **Go Offline Witness**: Go 1.26+ builds with zero external `require` entries; `go vet`, unit tests, and cross-language signed bundle parity tests pass.
- **Web Studio Template**: Node 26 Active LTS + pnpm 12 CI job verifies native `node --test` BFF security/Sig v2/OIDC JWKS/HITL unit tests, TypeScript 7 typecheck, standalone production build, and live BFF-to-Veronica SSE + tenant lifecycle E2E flow.

## Known Planned Improvements

1. **Additional Anti-Replay Backends**: Beyond in-memory bounded FIFO, local SQLite WAL, and WAL-logged PostgreSQL nonces (`VERONICA_POSTGRES_NONCE_UNLOGGED=1` optional), high-throughput deployments can add a Redis `NonceStorePort` adapter if needed.
2. **Untrusted Third-Party Module Sandboxing**: Built-in modules run inside trusted in-process or cleaned `subprocess` boundaries; hosting untrusted external modules requires dedicated container or microVM isolation for CPU, memory, filesystem, and egress controls.
3. **Standalone Distribution Packaging**: Future contract baselines plan to bundle `spec/contract/source_inputs` directly in standalone release wheels (in-repo execution currently supports auto path discovery, `VERONICA_CONTRACT_ROOT` override, and `VERONICA_DISABLE_CONTRACT_PATH_BOOTSTRAP=1`).
