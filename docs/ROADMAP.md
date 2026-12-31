<p align="right"><a href="ROADMAP.md"><strong>English</strong></a> · <a href="ROADMAP.zh-CN.md">简体中文</a></p>

# Veronica Roadmap

This roadmap tracks completed engineering milestones and upcoming priorities. See [Project Status](../STATUS.md) for verified subsystem details.

---

## Completed Milestones

1. **Architecture Blueprint & Contract Baseline**
   - Defined multi-tenant isolation, capability module lifecycle, data erasure, and reliability invariants in machine-checkable contracts.
2. **Zero-Dependency Core Runtime**
   - Delivered the pure-stdlib Python multi-tenant runtime, WorkOrder orchestration, RBAC roles, SQLite WAL persistence, and graceful shutdown draining.
3. **ASGI, Ed25519 & PostgreSQL Adapters**
   - Isolated Uvicorn ASGI hosting, 3-phase zero-downtime Ed25519 signing, and PostgreSQL persistence cleanly behind adapter boundaries.
4. **Governed Agent & Open-Protocol Loop**
   - Delivered model allowlists, pre-call budget reservations, hard circuit breakers, crash reconciliation, atomic tool-call deduplication, and cooperative run cancel.
   - Added branching tree sessions with verifiable full-tree erasure, reasoning-trace isolation, zero-CDN `/ui` workbench, OpenAI Chat/Responses gateways, and MCP (`2025-11-25`..`2024-11-05`).
5. **Cross-Language Audit & Cloud-Native HA**
   - Shipped the zero-dependency 13-command Go Witness, non-root read-only Kubernetes manifests, unified PostgreSQL 18 shared state with advisory locks and WAL-logged nonces, `X-Veronica-Sig-Version: 2`, bounded backpressure (`429`), and failover verification.
6. **Enterprise Control Plane & Four-SPA Web Suite**
   - Delivered fail-closed `/v1/platform/*` Control Plane APIs (tenant lifecycle, dynamic RBAC with CAS + anti-lockout, multi-provider registry & routing, budget freeze/recovery, and hash-chained audit ledger).
   - Shipped the decoupled **Node 26 + Vite 8 Four-SPA + Standalone BFF** suite (`spa/studio`, `spa/tenant-console`, `spa/control-plane`, `spa/public-surfaces`) with OIDC PKCE/JWKS login, built-in zero-CDN **Developer Docs** (`/tenant/api-docs`, `/admin/api-docs`), 4-tier catalog i18n, HITL tool gating, and copyable `templates/minimal-app/`.
7. **Autonomous Agent Core, Deterministic Verification & Multi-Protocol Harness**
   - Delivered task planning (`update_plan`), structured clarification (`ask_clarification`), honest completion gating (backed by a 52-scenario offline CI eval with 0% fake-done), and deterministic artifact verification (`sandbox_verify_artifact`) with verify–critique–refine loops.
   - Added zero-dep wire adapters for OpenAI, Anthropic Messages, and Gemini GenerateContent, bounded parallel read-only tools & subagents, governed external MCP clients, scoped memory with secret rejection, and matching Workspace/Admin UI panels.

---

## Next Engineering Priorities

| Priority | Initiative | Goal |
| :--- | :--- | :--- |
| **High** | Multi-Provider Tiered Routing & Live Multimodal Visual Critique | Route complex planning and visual review to stronger/multimodal models while keeping routine checks on lower-cost models; validate live cross-provider failover and visual critique–refine loops. |
| **Medium** | Multi-Replica Persistent / Stateless File Version Handles | Replace process-local `file_version` handles (used for optimistic concurrency on sandbox edits) with shared or stateless digest handles so edits survive worker restarts and multi-replica failover. |
| **Medium** | Web Studio Observability & Trust-Tier Visualization | Surface prompt-cache hit rates, `token_usage_summary` charts, 3-tier artifact trust badges, and verifier refinement traces directly in the Workspace and Console UI. |
| **Medium** | Governed Interactive Session Control Plane | Define zero-dependency control-plane primitives for bounded interactive leases, continuous budget checkpoints, human takeover fencing (`ControlEpoch`), one-time `ActionPermit`s, and privacy-isolated raw-media rules. |
| **Medium** | External Realtime Broker & Desktop Sandbox Reference | Connect decoupled external **Realtime Session Broker** (WebSocket first, optional WebRTC later) and **Desktop Control Sandbox** adapters with immediate local human stop and enforceable budget caps. |
| **Medium** | Optional Redis Anti-Replay & Stream-Lease Adapter | Provide an optional Redis `NonceStorePort` and active-stream lease backend alongside memory, SQLite WAL, and PostgreSQL for ultra-high-QPS deployments. |
| **Medium** | Standalone Release Wheel Packaging | Bundle `spec/contract/source_inputs` directly inside standalone release wheels. |
| **Medium** | Expanded Governed Modules & Untrusted Sandboxes | Add domain modules, container/microVM isolation for untrusted third-party modules, and optional WebSocket protocol server packages (`websockets`/`wsproto`) in future lockfiles. |

---

## Evolution Principles

- **Core Invariants First**: No new adapter or protocol may weaken tenant isolation, hard budget circuit breaking, instant revocation, or offline auditability.
- **Keep Core Minimal**: Python core runtime and Go Witness remain strictly zero-mandatory-dependency, isolating external runtimes behind adapters.
- **Fix In Place**: Evolve existing modules and docs directly rather than accumulating version-suffixed duplicate files.
