<p align="right"><a href="ROADMAP.md"><strong>English</strong></a> · <a href="ROADMAP.zh-CN.md">简体中文</a></p>

# Veronica Roadmap

This roadmap tracks completed engineering milestones and upcoming evolution priorities. See [Project Status](../STATUS.md) for current verified subsystem coverage.

## Completed Milestones

1. **Architecture Blueprint & Contract Baseline**: Defined domain boundaries, multi-tenant isolation, capability module lifecycle, data erasure governance, and reliability invariants across machine-checkable contracts.
2. **Zero-Dependency Core Runtime**: Delivered pure-stdlib Python multi-tenant runtime, WorkOrder orchestration, RBAC roles, SQLite WAL persistence, and single/multi-process verification topologies.
3. **ASGI, Ed25519 & PostgreSQL Adapters**: Integrated Uvicorn ASGI hosting, multi-key zero-downtime Ed25519 authentication, and PostgreSQL persistence cleanly behind adapter boundaries.
4. **Governed Agent Product Loop**: Delivered model allowlists, atomic `BP03R1` budget reservations + lease/epoch fencing + post-call hard circuit breaking, split-commit crash reconciliation, atomic tool-call deduplication (`AgentToolCallClaimPort`), cooperative run cancellation, branching tree sessions with proof-versioned v2 full-tree erasure tombstones, tri-split `reasoning_content` isolation, zero-CDN `/ui` streaming/branch workbench, Chat Completions SSE & Responses API (sync + SSE + ASGI WebSocket), and multi-revision MCP hosting (`2025-11-25` through `2024-11-05`).
5. **Cross-Language Audit & Cloud-Native HA**: Delivered the zero-dependency 13-command Go Witness, hardened non-root read-only Kubernetes manifests, unified PostgreSQL 18 shared CAS state + WAL-logged replay nonces with `pg_advisory_lock` fencing, `X-Veronica-Sig-Version: 2` canonical request signing, bounded stream backpressure (`429`) + `DRAINING` shutdown, and live multi-replica failover verification.
6. **Enterprise Multi-Tenant Control Plane & Customizable Web Studio Template**: Delivered fail-closed `/v1/platform/*` Control Plane APIs (SQLite + PostgreSQL 18 parity for tenant lifecycle `active`/`suspended`/`archived`, dynamic RBAC with CAS + anti-lockout, tenant-aware Model Provider Registry & Routing with env-var-only keys and live `/models` health probes, `BP03R1` budget recovery, and hash-chained audit ledger) alongside the decoupled **Node.js 26 Active LTS + Next.js 16 + TypeScript 7** Web Studio template (`apps/web/`, `deploy/compose/studio.yaml`) featuring server-side Sig v2 BFF, OIDC PKCE + pure-Node JWKS verification, live RBAC `policy_version` session eviction, Markdown/CSP-sandboxed Artifacts/Branch Tree Graph, server-enforced HITL tool approval gating, and a single-file plugin & branding customization entry point.

## Next Engineering Priorities

| Priority | Initiative | Goal |
| :--- | :--- | :--- |
| Medium | Governed Interactive Session Control Plane | Define isolated prototype/candidate governance contracts and zero-dependency control-plane primitives for bounded session leases, shared `BP03R1` continuous budget windows/checkpoints, `ControlEpoch` human takeover fencing, one-time `ActionPermit`s, separate observe/guide/input RBAC scopes, `BP03R2` raw-media exclusion, and versioned Go Witness verification |
| Medium | External Realtime Broker & Desktop Sandbox Reference | Implement decoupled external **Realtime Session Broker** (starting with bounded Server-to-Server WebSocket transport before optional WebRTC negotiation) and **Desktop Control Sandbox** adapters (progressing from read-only observation and non-interactive overlays to bounded interruptible input with local immediate stop and enforceable budget caps) |
| Medium | Optional Redis anti-replay & stream-lease adapter | Provide an optional Redis `NonceStorePort` and active-stream lease backend alongside in-memory, SQLite WAL, and WAL-logged PostgreSQL nonces for ultra-high-QPS deployments |
| Medium | Standalone release wheel packaging | Bundle `spec/contract/source_inputs` directly in standalone distribution wheels (in-repo runs support auto path discovery, `VERONICA_CONTRACT_ROOT`, and `VERONICA_DISABLE_CONTRACT_PATH_BOOTSTRAP=1`) |
| Medium | Expanded governed modules & untrusted container sandboxes | Add domain modules (knowledge retrieval, read-only code analysis) and full container/microVM isolation for untrusted external modules, plus optional WebSocket protocol server packages (`websockets`/`wsproto`) if bundled in future A3 lockfiles |

## Evolution Principles

- **Core Invariants First**: No new adapter or external protocol may weaken tenant isolation, hard budget circuit breaking, instant revocation, or offline auditability.
- **Keep Core Minimal**: The Python runtime core and Go Witness remain strictly zero-mandatory-dependency, isolating external runtimes behind explicit adapters.
- **Fix In Place**: Remediations evolve existing modules and docs directly rather than accumulating version-suffixed duplicate files.
