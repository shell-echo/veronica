<p align="right"><a href="TERMINOLOGY.md"><strong>English</strong></a> · <a href="TERMINOLOGY.zh-CN.md">简体中文</a></p>

# Veronica Terminology

This glossary defines Veronica's canonical domain vocabulary, naming rules, and information-layer boundaries across blueprints, contracts, runtime code, and docs. Exact schemas reside under `spec/blueprint/` and `spec/contract/`.

## Naming Conventions

- **Canonical Entities**: Authoritative facts, commands, decisions, revisions, and ports use PascalCase without spaces (such as `WorkOrder`, `AuditRecord`).
- **Revisions vs. Live Objects**: Immutable specs use `Revision`; transient runtime objects use `Instance`, `Session`, `Allocation`, or `Lease`.
- **Distinct Actions & Artifacts**: `Request`, `Command`, `Decision`, `Grant`, `Record`, `Receipt`, `Observation`, and `Evidence` carry distinct non-interchangeable semantics.
- **Adapter Isolation**: Framework/driver primitives (container IDs, pod names, SDK response payloads) must never replace canonical domain facts.

## Core Domain Vocabulary

| Term | Meaning & Boundary |
| :--- | :--- |
| `BusinessApplication` | External business system owning commercial truth outside Veronica |
| `ClientApplication` | Authorized client projection connecting a business system into Veronica |
| `Tenant` | Strict isolation boundary; cross-tenant data or operations fail closed (`403`) |
| `Principal` | Auditable actor inside a tenant used for auth, RBAC resolution, and ownership |
| `WorkOrder` | Admitted and governed unit of platform execution across domain authorities |
| `AgentRun` / `AgentSession` | Governed multi-turn Agent execution bounded by model grants, token budgets, and erasure proof rules |
| `Grant` | Explicit model allowlist and token-budget authorization issued to a principal |
| `GovernedModule` | Lifecycle-managed capability module requiring explicit admission and instant fail-closed revocation |
| `CapabilityInvocation` | Logical governed module invocation separated from transport retries |
| `PlatformEvent` | Append-only event projection derived from authoritative state transitions |
| `AuditRecord` | Append-only tamper-evident governance/security record verifiable offline |
| `Tombstone` | Tamper-evident erasure record proving logical clearing and (on SQLite) verified WAL checkpoint proof |
| `Telemetry` | Aggregate zero-PII liveness, readiness, and metric signals; never a substitute for authoritative state or audit |

## Non-Collapsible Trust Boundaries

- **Identity**: Authenticates caller or artifact reference; does not grant permission.
- **Scope**: Binds ownership to a tenant/principal; does not imply dispatchability or budget headroom.
- **Integrity**: Verifies digest parity; does not imply external cryptographic approval or formal Gate sign-off.
- **Admission vs. Dispatch**: Installed modules are unavailable until explicitly admitted, and remain blocked once deprecated/revoked or missing dependencies.

All unknown, missing, expired, conflicting, or cross-tenant inputs fail closed.

## Four-Layer Information Separation

1. **Authoritative State**: Current durable truth persisted exclusively by its logical domain owner.
2. **Audit**: Append-only tamper-evident execution and governance trail verified offline across Python and Go.
3. **Recording**: Governed troubleshooting/replay captures subject to retention and erasure policies.
4. **Telemetry**: `/health`, `/ready`, and Prometheus `/metrics`, strictly aggregate and zero-PII.
