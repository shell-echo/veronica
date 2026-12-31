<p align="right"><a href="TERMINOLOGY.md"><strong>English</strong></a> · <a href="TERMINOLOGY.zh-CN.md">简体中文</a></p>

# Veronica Terminology

This glossary explains Veronica's domain concepts and common engineering terms in plain language so developers, operators, and auditors share the same vocabulary. Exact machine-readable schemas live under `spec/blueprint/` and `spec/contract/`.

---

## Plain-Language Engineering Terms

Terms that appear frequently across Veronica's documentation:

| Term | Plain-Language Meaning |
| :--- | :--- |
| **Fail-Closed** | When anything is missing, unknown, expired, or misconfigured, the system **denies access or stops** instead of guessing or falling back unsafely. |
| **Fail-Open** | Used only for non-critical observability (such as trace export): if telemetry fails, user business requests keep running normally. |
| **CAS (Compare-and-Swap)** | Optimistic version check: a write succeeds only if the record's version still matches what the caller last read (otherwise returns HTTP `409` / `412`), preventing silent overwrites. |
| **HITL (Human-in-the-Loop)** | Sensitive actions (such as destructive commands or external publishing) pause and require explicit human approval before executing. |
| **SoD (Separation of Duties)** | The person who requests a sensitive action cannot approve their own request; a different authorized principal must review and approve it. |
| **BFF (Backend-for-Frontend)** | The server-side web gateway (`apps/web/server/`) between the browser and Veronica core. It keeps signing keys off the browser, manages login cookies/CSRF, and signs upstream requests. |
| **Sig v2** | Veronica's canonical server-to-server request signing protocol (`X-Veronica-Sig-Version: 2`), binding method, path, headers, tenant, principal, timestamp, and one-time nonce. |
| **Nonce (Anti-Replay)** | A unique one-time token attached to each signed request so a captured request cannot be replayed later. |
| **Tombstone** | A tamper-evident deletion record kept after erasing a session or project, proving the sensitive content was cleared and cannot be silently restored. |
| **Lease / Epoch Guard** | A short-lived execution lock with a monotonically increasing counter, ensuring a slow or crashed worker cannot overwrite newer work or double-charge budgets. |
| **CoW (Copy-on-Write)** | Updating structured streaming documents by producing a new immutable snapshot rather than mutating old versions in place, keeping UI rendering predictable and safe to roll back. |
| **WOPI** | Open protocol (Web Application Open Platform Interface) used to connect Veronica's Preview Service to pluggable Office editors such as Collabora Online. |
| **OTLP** | OpenTelemetry Protocol — the vendor-neutral standard format Veronica uses to export optional execution traces to Langfuse, Jaeger, Grafana Tempo, or an OTel Collector. |

---

## Core Domain Vocabulary

| Term | Meaning & Boundary |
| :--- | :--- |
| `BusinessApplication` | External business system owning commercial truth outside Veronica. |
| `ClientApplication` | Authorized client projection connecting a business system into Veronica. |
| `Tenant` | Strict multi-tenant isolation boundary; cross-tenant data or operations fail closed (`403`). |
| `Principal` | Auditable user or service identity inside a tenant used for authentication, RBAC, and ownership. |
| `WorkOrder` | Admitted and governed unit of platform execution across domain authorities. |
| `AgentRun` / `AgentSession` | Governed multi-turn Agent execution bounded by model grants, token budgets, and verifiable session erasure. |
| `Grant` | Explicit model allowlist and hard token-budget authorization issued to a principal. |
| `GovernedModule` | Lifecycle-managed capability module requiring explicit admission (`Admit`) before use and instant `403` blocking upon revocation (`Revoke`). |
| `CapabilityInvocation` | A logical module call, tracked separately from lower-level network or transport retries. |
| `PlatformEvent` | Append-only event projection derived from authoritative state transitions. |
| `AuditRecord` | Append-only, tamper-evident governance/security record verifiable offline in Python and Go. |
| `Tombstone` | Tamper-evident erasure record proving content was cleared (and on SQLite, that WAL truncation succeeded). |
| `Telemetry` | Aggregate, zero-PII liveness, readiness, and metric signals; never a substitute for authoritative state or audit records. |

---

## Naming Conventions

- **Canonical Entities**: Authoritative facts, commands, decisions, revisions, and ports use `PascalCase` without spaces (e.g., `WorkOrder`, `AuditRecord`).
- **Revisions vs. Live Objects**: Immutable specs use `Revision`; transient runtime objects use `Instance`, `Session`, `Allocation`, or `Lease`.
- **Distinct Actions & Artifacts**: `Request`, `Command`, `Decision`, `Grant`, `Record`, `Receipt`, `Observation`, and `Evidence` have distinct, non-interchangeable meanings.
- **Adapter Isolation**: Framework or driver identifiers (container IDs, pod names, third-party SDK payloads) must never replace canonical domain facts.

---

## Non-Collapsible Trust Boundaries

In security design, these four checks are independent — passing one never implies another:

- **Identity**: Proves *who* is calling; does **not** grant permission.
- **Scope**: Binds ownership to a tenant/principal; does **not** imply budget headroom or execution approval.
- **Integrity**: Verifies a file or snapshot digest matches; does **not** mean formal external sign-off was granted.
- **Admission vs. Dispatch**: Installing a module does not admit it; admitting it does not override revocation or quota limits.

---

## Four-Layer Information Separation

1. **Authoritative State**: Current durable truth persisted exclusively by its logical domain owner.
2. **Audit**: Append-only, tamper-evident execution and governance trail verified offline across Python and Go.
3. **Recording**: Governed troubleshooting/replay captures subject to retention and erasure policies.
4. **Telemetry**: `/health`, `/ready`, and Prometheus `/metrics` — aggregate and strictly zero-PII.
