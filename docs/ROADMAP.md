<p align="right"><a href="ROADMAP.md"><strong>English</strong></a> · <a href="ROADMAP.zh-CN.md">简体中文</a></p>

# Veronica Roadmap

This roadmap tracks completed engineering milestones and upcoming evolution priorities. See [Project Status](../STATUS.md) for current verified subsystem coverage.

## Completed Milestones

1. **Architecture Blueprint & Contract Baseline**: Defined domain boundaries, multi-tenant isolation, capability module lifecycle, data erasure governance, and reliability invariants across machine-checkable contracts.
2. **Zero-Dependency Core Runtime**: Delivered pure-stdlib Python multi-tenant runtime, WorkOrder orchestration, RBAC roles, SQLite WAL persistence, and single/multi-process verification topologies.
3. **ASGI, Ed25519 & PostgreSQL Adapters**: Integrated Uvicorn ASGI hosting, multi-key zero-downtime Ed25519 authentication, and PostgreSQL persistence cleanly behind adapter boundaries.
4. **Governed Agent Product Loop**: Delivered model allowlists, combined pre-call budget checks with post-call hard circuit breaking, split-commit crash reconciliation, proof-versioned multi-turn session erasure tombstones, zero-CDN `/ui` workbench, OpenAI non-streaming governed proxy subset, and dual-transport MCP tool hosting.
5. **Cross-Language Audit & Cloud-Native HA**: Delivered the zero-dependency 13-command Go Witness, hardened non-root read-only Kubernetes manifests, unified PostgreSQL 16 shared CAS state + WAL-logged replay nonces with `pg_advisory_lock` fencing, and live multi-replica failover verification.

## Next Engineering Priorities

| Priority | Initiative | Goal |
| :--- | :--- | :--- |
| Medium | Optional Redis anti-replay & rate-limit adapter | Provide an optional Redis `NonceStorePort` backend alongside in-memory, SQLite WAL, and WAL-logged PostgreSQL nonces for ultra-high-QPS deployments |
| Medium | Standalone release wheel packaging | Bundle `spec/contract/source_inputs` directly in standalone distribution wheels (in-repo runs support auto path discovery, `VERONICA_CONTRACT_ROOT`, and `VERONICA_DISABLE_CONTRACT_PATH_BOOTSTRAP=1`) |
| Medium | Expanded governed modules & untrusted container sandboxes | Add domain modules (knowledge retrieval, read-only code analysis) and full container/microVM isolation for untrusted external modules |

## Evolution Principles

- **Core Invariants First**: No new adapter or external protocol may weaken tenant isolation, hard budget circuit breaking, instant revocation, or offline auditability.
- **Keep Core Minimal**: The Python runtime core and Go Witness remain strictly zero-mandatory-dependency, isolating external runtimes behind explicit adapters.
- **Fix In Place**: Remediations evolve existing modules and docs directly rather than accumulating version-suffixed duplicate files.
