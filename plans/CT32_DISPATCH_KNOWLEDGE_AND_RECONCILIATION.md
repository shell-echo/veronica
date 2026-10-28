# CT32 Dispatch knowledge and reconciliation

## Status and phases

`accepted / dispatch-knowledge-slice-closed`. F07.3 is indexed before Contract writes.
The clean execution baseline is held in task context only. Implementation,
validation, independent review and local commits are authorized; push is not.
Authority/reuse locking, implementation, final current/no-Git verification,
independent review and local closeout are complete. Zero slice items remain.

## Authority inputs and ownership

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Inputs: member08 dispatch knowledge/external effects, Provider convergence and
failure obligations; ADR-BP04-003-R1; member03 Provider references and
Transformation completion; member04 authorization/control boundaries;
member00 canonical rules and member01 fact authority matrix. Launch verifies
the entire accepted package. CT02/CT07 helpers and CT12 executable completion
consumer are pinned implementation inputs, not architecture sources.

Dispatch Reliability alone writes disposition, normalized capability/platform
technical outcome and dispatch-scoped reconciliation. Provider Convergence
supplies protected observations. BP03 retains authorization, safety and handling;
BP02 retains Provider lifecycle and semantic completion. BP04 resource lifecycle
owns Lease/fencing predicates. Delivery receipts grant none of these facts.

## Scope, reuse and finite profile

One fixed operation/payload/Capability/Profile/Provider/configuration and
Tenant-or-Principal scope with one authenticated tenant Principal per bounded
journal, with distinct immutable attempts. The actor must contract from that
scope; this includes CT12's existing tenant-scoped Transformation profile.
Protected current guard cuts and protected transport/Provider/reconciliation
evidence are explicit trust premises. Every fact references exact bindings,
predicates, idempotency contract, Lease/fencing and causal predecessors.
Attempt creation conservatively records possibly-dispatched/unknown. No-send
proof, exact external idempotency or one explicit reconciliation safe-action
successor is required for retry, with fresh eligibility and authorization.
Conflicting observations remain available and unknown until governed resolution;
cancel signals and late results cannot restore current eligibility.

Compare CT10 Provider validation/checkpoint, CT12 completion, CT17 Credential
release and CT30 publication: none is a generic dispatch owner. Reuse CT02/CT07
identity, canonicalization and records; add the missing finite dispatch oracle.
Reuse CT12 unchanged through an explicit BP04-owned transport projection verifier
and actual decide/consume integration. A second BP02 completion implementation
would duplicate authority. SQL/workflow/broker infrastructure can eventually
provide durability but cannot define these facts; no infrastructure/dependency
is selected or introduced by this slice.

Commands commit staged immutable facts, current pointers and idempotency results
atomically in memory. Whole-journal reconstruction checks runtime state before
actions or reads. Pre-commit failure changes nothing; post-commit response loss
does not imply no dispatch. Protected evidence may arrive after revocation.
One active operation supports bounded retries and explicit reconciliation over
the complete observation cut. Full Provider callback ingestion is deferred;
unregistered-attempt evidence fails closed rather than inventing an attempt.

## Non-goals and limits

No real send, durable store, distributed/concurrent/process-crash guarantee,
Provider private vocabulary/authentication/ingestion service, live revocation
discovery, CT09 dispatchability execution, generic BP02 completion, physical
delivery, usage recognition, dependency/tool/Blueprint change, feasibility rerun,
complete Contract or Application. Guards are protected projections, not claims
that all upstream owner models are composed. Only Transformation is an actual
BP02 consumer integration. No clock or cached result creates authority.

## Paths and writers

Main owns implementation/schema/launcher/catalog/docs and integration. A scoped
delegate owns tests/fixtures after a concrete API handoff. Independent reviewers
are read-only and receive exact candidate commits; no agent creates children.

- STATUS.md
- plans/README.md
- plans/CT32_DISPATCH_KNOWLEDGE_AND_RECONCILIATION.md
- plans/contract_foundation/CT32_REVIEW.md
- spec/contract/candidates/dispatch_v1/README.md
- spec/contract/candidates/dispatch_v1/ENCODING.md
- spec/contract/candidates/dispatch_v1/catalog.json
- spec/contract/candidates/dispatch_v1/run.py
- spec/contract/candidates/dispatch_v1/validate_dispatch.py
- spec/contract/candidates/dispatch_v1/schemas/dispatch.schema.json
- spec/contract/candidates/dispatch_v1/tests/test_dispatch_contract.py
- spec/contract/candidates/dispatch_v1/fixtures/cases.json

Owned temporary paths: `plans/contract_foundation/.checks/ct32-*` only.

## Validation and acceptance

Path/whitelist/JSON/AST and git diff --check; finite positive and failure cases
for exact bindings, unknown, unsafe retry, conflicts, cancel/revoke late results,
reconciliation, restart, idempotency and corruption. Real CT12 decide/consume
tests must use verified CT32 source outcomes, not hand-made equivalent rows.
Current/no-Git tests and fixtures run on identical final runtime bytes, without
copying the admitted environment. Run unchanged CT12 regression tests. Manual
Python uses -I -S -B. Independent security/reliability and semantic reviews must
close findings. Tests/review are Repository evidence, not platform Gates.

## Stop, rollback, deviations and remaining risks

Stop affected writes on authority/scope/input drift, failed tool admission,
invalid evidence, unexplained state changes or unclosed required findings.
Preserve reviewable changes and update this plan before scope changes. Rollback
uses explicit follow-up commits, never history rewrite. Integration inspection
expanded the initial Principal-only finite profile to exact Tenant-or-Principal
scope with an authenticated contracting Principal, before the dependent write;
this preserves CT12's existing scope rather than relabeling its operation.
Final current/no-Git combinations each passed 40 tests and 40 scenarios;
unchanged CT12 passed 42 regression tests. All 333 runtime files matched source
and export bytes before and after execution. An independent review Major about
silently compressed duplicate journal commands is closed: restoration rejects
duplicate persisted events, while live retries remain idempotent. Final independent
security/reliability and semantic reviews each report 0 blocker / 0 major / 0 minor.
Path/whitelist/JSON/AST/local-link and diff checks passed. Owned exports were
removed and all related commands ended. See [review](contract_foundation/CT32_REVIEW.md).
Protected input completeness and source authentication remain assumptions;
production delivery and maturity remain separate work.

Next, independently plan F07.4 resource lifecycle/Lease/fencing/time
against accepted member08 and ADR-BP04-004-R1. Later slices and complete
Contract/Application remain separate, unsized work.
