# CT35 Atomic capacity reservation and bounded fairness

## Status and phases

`accepted / capacity-reservation-slice-closed`. F07.6 has zero remaining slice
items. Implementation, final current/no-Git validation, independent review and local
commits are complete. Main owned design, core and integration; the scoped test
writer handed ownership back before final integration. Push is not authorized.
See the [review record](contract_foundation/CT35_REVIEW.md) for evidence and limits.

## Authority and ownership

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Inputs: member08 Capacity authority, failure obligations and ADR-BP04-006-R1;
member00 canonical identity/lineage; member01 owner matrix and local transactions;
member04 authorization contraction; member05 Budget authority and separation.
The complete accepted package is checked at launch. Pinned CT34 and its existing
primitives are reuse inputs, not architecture sources.

Capacity Authority alone writes admissions, reservations and bucket watermarks.
BP03 owns authorization; BP03R1 owns Budget and measured technical usage; Resource
Lifecycle owns Lease/fencing and protected clearance. Capacity grants none of
these, Provider success, Artifact eligibility, completion or BP01 recovery.

## Scope and design

Finite fixed requests and dedicated Tenant buckets; exact subject, actor/product
lineage, Capability/Profile/Binding/configuration, resource class, region/failure
domain, priority/fairness class, every bucket/policy, quantity/duration, budget
non-substitution reference and idempotency remain bound. At most 8 requests,
8 buckets, 16 use observations per request and 64 committed commands. The fixed
versioned policy uses one priority/fairness class, FIFO and queue bounds per Tenant and no borrowing;
no other request overtakes a pending earlier request of that Tenant. Other Tenants
remain independent. Backpressure/shedding produce explicit denied decisions;
unknown current policy/authorization or unresolved resource use gives unresolved.
This is a finite admission-order bound, not a real-time service guarantee.

Submit produces an immutable queue ticket. Admission records allowed/denied/
unresolved and exact before/after bucket watermarks. All requested quantities are
reserved atomically or none are. One allowed admission creates one versioned
reservation. Attach/renew/release/expire/revoke bind expected current reservation
and global command CAS. An exact execution/resource may have only one unreleased
attachment. Idempotency binds complete payloads; exact replay cannot revive a
terminal reservation. Expiry is an explicit successor, never a timer mutation.

Expire/revoke remove consumption eligibility but retain allocated units until
explicit release. Attached resources require a protected Resource Lifecycle
clearance on the complete current use-observation cut before release. Measured
observations are never erased. Late evidence after release blocks new affected
bucket use until an explicit release successor consumes a new current clearance;
that successor does not subtract the allocation again. Reconciliation records
only describe mismatch and never change buckets or reservation heads. These are
protected-input premises; no actual Resource Lifecycle clearance composition is
claimed. New operational evidence cannot become accounting authority.

A directed adapter consumes the exact current attached CT35 reservation, all
bucket predicates and lineage/resource/purpose bindings before generating and
comparing CT34's command-bound capacity guard. Only byte-unit reservations project
into CT34's available-byte field; start calls actual CT34 plus CT11 prerequisite
consumption, and resume calls actual CT34. Other authorization/handling/eligibility/
Lease checks remain with their owners. No upstream candidate changes are allowed.

## Reuse comparison

Reuse admitted JSON Schema/JCS, existing canonical records/lineage and actual CT34
consumption. PostgreSQL transactions can atomically update rows; Redis-like atomic
scripts can bound counter updates. Neither by itself supplies Veronica owner
facts, typed authorization/Budget separation, immutable lifecycle successors or
complete-current protected source cuts. The finite missing semantic oracle is
implemented locally; no database, distributed scheduler or cache is selected or
installed. Production fairness algorithms and deployment locks belong to later
independent slices.

## Non-goals

No physical reservation/execution, distributed concurrency/durability, real clocks,
complete BP03/Resource Lifecycle/accounting composition, shared cross-Tenant pools,
policy hot replacement, priority preemption, production starvation bound, Blueprint
or tool/dependency changes, feasibility rerun, full Contract or Application.

## Paths and writers

Main owns core/schema/launcher/catalog/docs and integration. A scoped delegate may
own only tests/fixtures after explicit handoff; reviewers are read-only and have no
children. Whitelist:

- STATUS.md
- plans/README.md
- plans/CT35_CAPACITY_RESERVATION_AND_FAIRNESS.md
- plans/contract_foundation/CT35_REVIEW.md
- spec/contract/candidates/capacity_v1/README.md
- spec/contract/candidates/capacity_v1/ENCODING.md
- spec/contract/candidates/capacity_v1/catalog.json
- spec/contract/candidates/capacity_v1/run.py
- spec/contract/candidates/capacity_v1/validate_capacity.py
- spec/contract/candidates/capacity_v1/schemas/capacity.schema.json
- spec/contract/candidates/capacity_v1/tests/test_capacity_contract.py
- spec/contract/candidates/capacity_v1/fixtures/cases.json

Owned temporary paths: `plans/contract_foundation/.checks/ct35-*` only.

## Verification

Check JSON/AST, exact physical paths/whitelist, local links and git diff --check.
Test final-unit races, all-bucket rollback/denied watermarks, unknown/denied inputs,
FIFO/Tenant isolation, no borrowing, duplicate/conflicting attach/release, exact
execution ownership, expiry/renew races, terminal cleanup and late use, diagnostic
non-mutation, source/revision/rebinding integrity, restart/duplicate history,
before/after-commit failure, and actual CT34/CT11 consumption with stale capacity
refusal. Current/no-Git tests and fixtures must execute identical committed runtime
bytes using the separately admitted tool root; no environment copy. Run unchanged
CT34 regressions. All manual Python uses -I -S -B. Independent security/reliability
and semantic reviewers must review the exact committed candidate and close findings.

## Accepted verification result

Current checkout and no-Git export each passed **38 tests / 38 scenarios**.
Unchanged CT34 regression passed **38 tests**. All **357** committed runtime files
matched source/export bytes before and after execution. JSON/AST, local links,
physical paths/whitelist and diff checks passed. Both independent, non-writing
reviewers examined the exact committed implementation and reported **0 Blocker /
0 Major / 0 Minor**. No finding remains open. Test/reviewer commands ended and
owned temporary exports were removed. No Blueprint, upstream candidate, dependency
or admitted environment changed; no material scope deviation occurred.

## Stop, rollback, deviations and risks

Stop affected writes on authority/input drift, unexplained worktree changes,
invalid tools/evidence or unclosed necessary findings. Update this plan before
material scope/input changes. Preserve reviewable diff; rollback uses a new explicit
commit, never a reset or rewritten shared history. No material deviation remains.
Protected currentness/authenticity (including after rejected input attempts), finite policy, absent global/physical/durable
composition and independent owner predicates remain limits after acceptance.
Repository verification is not a platform Gate or production approval.

Next independently plan F07.7 platform events and operability under member08 and
ADR-BP04-007-R1. Full Contract and Application remain unfinished, without a fixed
count of unplanned implementation steps.
