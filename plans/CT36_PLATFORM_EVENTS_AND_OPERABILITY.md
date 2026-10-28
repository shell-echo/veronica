# CT36 Platform events and operational convergence

## Status and phases

`accepted / event-operability-slice-closed`. F07.7 has zero remaining slice items.
Implementation, current/no-Git validation, necessary independent review and local
commits are complete. Main owned core/integration; the scoped test writer returned
ownership after its processes ended. No push is authorized.
See the [review record](contract_foundation/CT36_REVIEW.md) for evidence and limits.

## Authority and ownership

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Inputs: member08 Platform events and operability, failure/adversarial obligations,
ADR-BP04-007-R1; member00 canonical identity and lineage; member01 fact ownership,
writer exclusion and cross-context transactions; member04 authorization contraction.
The complete accepted package is checked by the isolated launcher.
Pinned CT35 and CT33 are implementation reuse inputs, not architecture sources.

Platform Event and Operability Authority alone owns event envelopes, append and
stream-local sequences, consumer cursors/gaps/replay, logical retention decisions
and operational procedure facts. Source owners retain domain payload meaning and
current state. BP03 owns operation authorization; Resource Lifecycle owns Lease
and fencing. Infrastructure observations never supply missing owner convergence.

## Scope and finite design

At most four fixed Tenant-scoped streams, 32 events per stream, 64 commands,
512 facts, one declared operational procedure and four affected authority boundaries.
Each stream binds its exact CT35 request scope, source configuration, projection,
retention policy and consumer identity. Identity projection retains the full source
fact payload with its Digest; events bind exact source fact/ref, source cut and
stream-local cursor. Actual CT35 adapter validates current owner integrity and
source membership before append, without writing the source. Historical events
remain historical when capacity advances. Protected-source `apply` is a finite
fixture boundary, not a generic authentication gateway.

Consumers bind exact event, stream, source cut, projection, retention decision and
expected cursor. Duplicate and replay resolve explicitly; a skipped, missing,
compacted or retention-lost event never silently advances the cursor. Logical
compaction/retention append decisions and leave immutable history intact; they are
not physical deletion or BP03 retention authority. No gap-repair/reset API is added.

One immutable operation descriptor covers backup, restore, upgrade, configuration
rotation, secret rotation, schema/data migration, drain, rollback or single-region
failure-domain recovery. It binds source/target revisions, region/failure domain,
affected authority subjects/revisions, preconditions, purpose and operation identity.
Begin, checkpoint and reconciliation bind exact predecessors, current operation
specific BP03 authorization and fencing. Observations (tool exit, health or restored
bytes) only accumulate evidence. Each affected boundary supplies a protected exact
result on the full observation/checkpoint cut; outcomes remain succeeded/failed/
unknown, and only complete current success passes the finite reuse predicate.
Late observations/checkpoints invalidate prior convergence until a new explicit
reconciliation. Current actual CT33 proof/check_use is consumed at the directed
operation boundary and at reuse; resource revision/holder/token drift blocks reuse.
CT33 authorization does not authorize CT36; separate BP03 input is mandatory.

All commands use local expected-current CAS, complete-payload idempotency, staged
atomic commit and typed history reconstruction. No command writes another owner.
No hidden distributed transaction or physical operation is implied by an adapter.

## Reuse and alternatives

Reuse admitted JSON Schema/JCS, canonical record/lineage primitives, CT35 source
facts and CT33 current Lease/fencing consumption. CT30 Outbox/Inbox was compared:
its synthetic owner-state and Inbox watermark are useful primitives but are not
CT36 source meaning or event cursors. Direct CT35 projection exercises a concrete
prior owner without changing it. Already-listed PostgreSQL/Outbox, object storage
and durable workflow engines can persist/order data and orchestrate procedures;
they cannot by themselves supply Veronica ownership, current authority cuts or
cross-owner convergence. Implement only the missing finite semantic oracle here.
No backend, package or technology is selected, installed or upgraded; no external
protocol support or new version claim is made.

## Non-goals

No Blueprint or upstream candidate edits, tool/dependency changes, feasibility
reruns, event broker, physical export/deletion, actual backup/restore/upgrade or
secret material rotation, wall-clock ordering, multi-region recovery, distributed
or durable transactions, full BP03/owner compositions, F07.8 observability,
F07.9 ReliabilityProfile, complete Contract, Application or platform maturity.

## Paths and writers

Main owns every path except explicitly delegated tests/fixtures. Reviewers are
read-only and do not create children. Whitelist:

- STATUS.md
- plans/README.md
- plans/CT36_PLATFORM_EVENTS_AND_OPERABILITY.md
- plans/contract_foundation/CT36_REVIEW.md
- spec/contract/candidates/operability_v1/README.md
- spec/contract/candidates/operability_v1/ENCODING.md
- spec/contract/candidates/operability_v1/catalog.json
- spec/contract/candidates/operability_v1/run.py
- spec/contract/candidates/operability_v1/validate_operability.py
- spec/contract/candidates/operability_v1/schemas/operability.schema.json
- spec/contract/candidates/operability_v1/tests/test_operability_contract.py
- spec/contract/candidates/operability_v1/fixtures/cases.json

Owned temporary paths: `plans/contract_foundation/.checks/ct36-*` only.

## Validation and acceptance

Verify exact physical paths/whitelist, JSON/AST, local links and git diff --check.
Current/no-Git tests and fixtures use identical committed runtime bytes and the
separately admitted original tool root. No environment copy; every manual Python
uses -I -S -B. Run unchanged CT35 and CT33 regressions. Required cases: scoped
sequences, gap/duplicate/reordering/replay/cursor/Digest/current-policy mismatch,
compaction and retention loss, source non-mutation, cross-lineage rejection,
partial restore, failed migration despite successful tool exit, rotation overlap,
stale fencing/authorization, exact complete authority-result cuts, late evidence,
CAS/rebinding/idempotency, typed reconstruction and both commit failure windows.
Independent non-writing security/reliability and semantic reviewers inspect an
exact committed candidate; all necessary findings close before acceptance.

## Accepted verification result

Current checkout and no-Git export each passed **33 tests / 33 scenarios**.
Unchanged CT35 **38** and CT33 **33** regression tests passed. All **365** committed
runtime files matched source/export bytes before and after execution. JSON/AST,
local links, exact physical paths/whitelist and diff checks passed. Independent
non-writing security/reliability and semantic reviewers examined the exact committed
candidate and each reported **0 Blocker / 0 Major / 0 Minor**. No finding remains
open. Test/reviewer commands ended and owned temporary exports were removed.
No Blueprint, upstream candidate, tool dependency or admitted environment changed.

## Stop, rollback, deviations and remaining risks

Stop affected writes on authority/input drift, unexplained worktree changes,
invalid tools/evidence or unresolved necessary findings. Update this plan before
material input/scope/validation changes. Preserve a reviewable diff; rollback uses
a new explicit commit, never reset or shared-history rewriting. No material deviation occurred.
Protected source authenticity, complete current journals (including after rejected
attempts), simulated authority convergence and finite in-memory serialization remain
limits. A rejected transaction cannot persist newly supplied negative owner inputs;
upstream sources must not present an older cut as current. Full mandatory gateway
composition and actual infrastructure recovery remain separate work.

Next independently plan F07.8 vendor-neutral observability under member08 and
ADR-BP04-008-R1. Full Contract and Application remain unfinished; unplanned work
is not represented as a fixed number of implementation steps.
